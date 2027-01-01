"""Compare saved finding evidence and test the opt-in viewer on isolated reports."""
import argparse
import contextlib
from pathlib import Path
import re
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright  # noqa: E402

from piarun.report.scan_files import Format  # noqa: E402
from tests.contract.budgets import over_budget  # noqa: E402
from tests.pages import findings as data  # noqa: E402
from tests.pages.finding_browser import browser_for, open_report  # noqa: E402
from tools.report_server import served  # noqa: E402


ROOT = '#report-page'
COMPARED = {
    'accessanalyzer': 'accessanalyzer-not-configured',
    'awslambda': 'awslambda-function-env-secrets',
    'secretsmanager': 'secretsmanager-secret-policy-public',
}
def _view(page, url, address, marker):
    page.goto(url + address)
    page.locator(ROOT).get_by_text(marker, exact=False).first.wait_for()
    return page.locator(ROOT)


def _compact(value):
    return re.sub(r'\s+', ' ', value).strip()


def _strings(value):
    if isinstance(value, str):
        if len(value) >= 5:
            yield _compact(value)
    elif isinstance(value, (dict, list)):
        for child in value.values() if isinstance(value, dict) else value:
            yield from _strings(child)


def _comparison(context, folder):
    results = data.baseline_results()
    old = data.written(folder / 'former', results).as_uri()
    new = data.written(folder / 'preview', results, preview=True).as_uri()
    former, old_errors = open_report(context, old)
    preview, new_errors = open_report(context, new)
    atoms = set()
    try:
        for service, rule in COMPARED.items():
            finding = results['services'][service]['findings'][rule]
            listing = f'#services.{service}.findings'
            _view(former, old, listing, finding['description'])
            former.locator(f'#list-{rule} button.finding').click()
            former.locator(f'#item-{rule}').wait_for()
            before = _compact(former.locator(f'#list-{rule}').text_content())
            shown_before = {value for value in _strings(finding) if value and value in before}
            target = _view(preview, new, f'{listing}.{rule}.items', finding['description'])
            after = _compact(target.text_content())
            absent = sorted(value for value in shown_before if value not in after)
            assert not absent, (service, rule, absent[:12])
            atoms.update(shown_before)
        assert len(atoms) >= 24, len(atoms)
        assert not old_errors + new_errors, old_errors + new_errors
        return len(atoms)
    finally:
        former.close()
        preview.close()


def _check_context(page, url):
    bucket = page.locator(f'{ROOT} .finding-checked-item').filter(has_text=data.BUCKET)
    bucket.get_by_text('Resource details', exact=True).click()
    if url.startswith('file:'):
        bucket.get_by_text(data.CENSUS, exact=False).wait_for()
        return
    bucket.get_by_text('The scan summary provides partial resource context.', exact=True).wait_for()
    bucket.get_by_role('link', name='Open resource page for its collection context and related resources').click()
    page.locator(ROOT).get_by_text(data.CENSUS, exact=False).first.wait_for()
    _view(page, url, data.ITEMS, 'Verify the key configuration.')


def _check(context, url, theme):
    page, errors = open_report(context, url)
    try:
        listing = _view(page, url, data.FINDINGS, 'Cross-resource encryption')
        assert page.locator('html').get_attribute('data-theme') == theme
        search = listing.get_by_label('Search findings')
        search.fill('a phrase absent from every finding')
        finding = listing.get_by_role('link', name=re.compile('Cross-resource encryption'))
        assert not finding.is_visible()
        search.fill('Cross-resource encryption')
        finding.click()
        page.locator(ROOT).get_by_text('Verify the key configuration.', exact=False).first.wait_for()
        page.locator(f'{ROOT} .finding-checked-item').first.wait_for()
        shown = page.locator(ROOT).text_content()
        values = (data.QUEUE, data.TOPIC, data.INSTANCE, data.ITEM_KEY, data.FINGERPRINT, 'TopicAccessDenied', 'retention')
        for value in values:
            assert value in shown, value
        assert 'INCOMPLETE' in shown.upper()
        assert not page.locator(f'{ROOT} img').count(), 'untrusted finding created an image'
        assert not page.locator(f'{ROOT} a[href^="javascript:"]').count()
        assert not page.evaluate('Boolean(globalThis.findingInjected)')
        assert page.locator(f'{ROOT} a[href$="{data.INSTANCE}.view"]').count()
        _check_context(page, url)
        former = page.locator(ROOT).get_by_role('button', name='Open former finding view and exports')
        former.click()
        page.wait_for_url(re.compile(r'\?finding_view=former#'))
        _view(page, url + '?finding_view=former', data.FINDINGS, 'Cross-resource encryption')
        assert page.locator(f'#list-{data.RULE}').count() == 1
        graph = _view(page, url, '#services.iam.attack_paths_p5d', 'Synthetic trust data was unavailable')
        assert 'fixture-subject' in graph.text_content() and 'fixture-target' in graph.text_content()
        assert not errors, errors
    finally:
        page.close()


def _cases(context, folder, theme):
    for size, version in enumerate((True, False)):
        for stored in Format:
            case = folder / f'{size}-{stored.value}'
            snapshot = data.written(case, data.mixed_results(), stored=stored, preview=True, historical=not version)
            with contextlib.ExitStack() as stack:
                url = stack.enter_context(served(snapshot)) if stored == Format.SQLITE else snapshot.as_uri()
                _check(context, url, theme)


def _seconds(action):
    started = time.perf_counter()
    action()
    return time.perf_counter() - started


def _budget_case(context, folder, size):
    url = data.written(folder, data.budget_results(size), preview=True).as_uri()
    page, problems = open_report(context, url)
    try:
        marker = 'Cross-resource encryption'
        opened = _seconds(lambda: _view(page, url, data.FINDINGS, marker))

        def find():
            page.locator(ROOT).get_by_label('Search findings').fill(marker)
            assert page.locator(ROOT).get_by_role('link', name=marker).count() == 1

        searched = _seconds(find)
        last = f'q-{(size - 1) // 6 * 6:06}'

        def reach_last():
            listing = _view(page, url, data.ITEMS, 'q-000000')
            if not listing.get_by_text(last).count():  # A long list has pages.
                listing.get_by_role('button', name='Last page').first.click()
                listing.get_by_text(last).first.wait_for()

        listed = _seconds(reach_last)
        assert not problems, problems
        return {'open': [opened], 'search': [searched], 'list': [listed]}
    finally:
        page.close()


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes', nargs='*', type=int, default=[], choices=(300, 1500, 6000))
    options = parser.parse_args(arguments)
    with tempfile.TemporaryDirectory(prefix='piarun-finding-preview-', ignore_cleanup_errors=True) as directory, \
            sync_playwright() as playwright:
        home, timings = Path(directory), {}
        for theme in ('light', 'dark'):
            with contextlib.closing(browser_for(playwright, home / ('browser-' + theme), theme)) as context:
                atoms = _comparison(context, home / ('evidence-' + theme))
                _cases(context, home / theme, theme)
                print(f'{theme}: {atoms} legacy evidence values preserved; both formats and schemas checked')
                if theme == 'light':
                    timings = {size: _budget_case(context, home / str(size), size) for size in options.sizes}
        problems = over_budget(timings)
        for size, values in timings.items():
            description = ', '.join(f'{name} {samples[0]:.3f}s' for name, samples in values.items())
            print(f'Finding preview with {size} resources: {description}', flush=True)
        assert not problems, problems


if __name__ == '__main__':
    main()
