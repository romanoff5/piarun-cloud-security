"""Checks of the frame of the HTML report: its functions in Node, and its behaviour in an installed browser.

    python -B tools/verify_report_frame.py

The pages of resources and findings are replaced by small ones, so this also checks the contract in
piarun/report/viewer/js/pages.js. tools/verify_report_design.py checks the whole report.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from piarun.report.scan_files import Format  # noqa: E402
from tools.report_frame import DIALOG, FILTERS, SERVICE_ROWS, SETTINGS, entry, switch_theme  # noqa: E402
from tools.report_frame_checks import (  # noqa: E402
    appearance, check, dialogs, equal, go, narrow, open_dialog, print_view, reduced_motion, saved_files, switches, text, title)
from tools.report_frame_sample import HOSTILE, LBS, hostile, sample, serve, write_sample  # noqa: E402


def run_node():
    """The functions that need no page."""
    node = shutil.which('node')
    check(node, 'Node is needed')
    tests = sorted(str(path) for path in (ROOT / 'tests/contract/viewer').glob('*.test.js'))
    check(tests, 'no tests for Node')
    done = subprocess.run([node, '--test', *tests], capture_output=True, encoding='utf-8', timeout=60)
    check(done.returncode == 0, (done.stdout + done.stderr)[-4000:])


def addresses(page, url):
    """Back and Forward (W1), pages without content (W2) and titles (W4)."""
    go(page, url)
    title(page, 'Dashboard')
    for address, name in (('services.awslambda.findings', 'Lambda Dashboard'), ('', 'Dashboard'), (LBS[1:], 'ELBV2 Lbs')):
        page.evaluate('address => { location.hash = address }', address)
        title(page, name)
    for step, name in ((page.go_back, 'Dashboard'), (page.go_back, 'Lambda Dashboard'), (page.go_forward, 'Dashboard'),
                       (page.go_forward, 'ELBV2 Lbs')):
        step()
        title(page, name)
    go(page, url, '#services.elbv2.filters.internal.items')
    title(page, 'Internal load balancers')
    page.wait_for_selector('role=button[name="CSV"]')
    for address, name in (('graph', 'ELBV2 Graph'), ('nosuch', 'Page not found')):  # Pages that no list names.
        go(page, url, '#services.elbv2.' + address)
        title(page, name)
    check('no such page' in text(page) and 'Nothing here' in text(page), text(page))
    go(page, url, '#services.iam.findings')
    check('IAM was not read in this scan' in text(page), 'an unread service looks empty')
    go(page, url, '#services.nosuch.findings')
    check('no such page' in text(page) and 'services.nosuch.findings' in text(page), 'an unknown address is not named')


def contract(page, url):
    """What the frame asks of the pages, and what it does if one fails, is empty or is late."""
    go(page, url, LBS)
    page.wait_for_selector('text=Page of services.elbv2.regions.id')
    page.click('role=button[name="CSV"]')
    page.click(FILTERS)
    check(page.is_visible('role=textbox[name="Name"]'), 'the filters of the page are missing')
    page.click(SETTINGS)
    switch_theme(page)
    page.keyboard.press('Escape')
    equal(page.evaluate('calls'), [['show', LBS[1:], True, 'object'], ['save', LBS[1:], 'csv'], ['theme', False]], 'calls')
    page.click('role=button[name="JSON"]')
    check('The disk is full' in page.locator(DIALOG).inner_text(), 'a file that is not saved is not reported')
    page.keyboard.press('Escape')
    for part, reason in (('regions', 'No regions <b>today</b>'), ('dns_domains', 'The page is empty.')):
        page.evaluate('address => { location.hash = address }', 'services.elbv2.' + part)
        page.wait_for_selector('role=alert')
        check(reason in text(page) and not page.is_visible('role=button[name="CSV"]'), f'{part}: {text(page)}')
    page.evaluate("location.hash = 'services.elbv2.listeners'")
    page.wait_for_function("calls.at(-1)[1] === 'services.elbv2.listeners'")
    page.evaluate("location.hash = ''")
    page.wait_for_timeout(600)
    check(page.locator(SERVICE_ROWS).count() == 7 and 'Page of' not in text(page), 'a late page replaces the one that is open')
    check(not page.is_visible('role=button[name="CSV"]'), 'a late page offers its files on the one that is open')
    equal([call[0] for call in page.evaluate('calls')].count('leave'), 4, 'each page is left once')


def hostile_values(page, url):
    """Nothing from the results becomes an element or runs, on any page or in any dialog."""
    go(page, url)
    for name in ('Execution Details', 'Resources Details'):
        check('onerror' in open_dialog(page, name).inner_text(), f'{name} leaves out the value')
        page.keyboard.press('Escape')
    for address in ('', f'#{quote(HOSTILE)}', f'#services.{quote(HOSTILE)}.findings', f'#services.{quote(HOSTILE)}.x'):
        go(page, url, address)
        found = page.evaluate("[typeof hacked, document.querySelectorAll('img, main script').length]")
        equal(found, ['undefined', 0], address)
    go(page, url)
    check(page.locator(SERVICE_ROWS).last.inner_text().endswith('(not verified)'), 'an unknown status looks verified')


def sources(page, folder, results):
    """A damaged file, and a report server that answers or does not."""
    go(page, write_sample(folder, 'damaged', None).as_uri())
    check('missing or damaged' in text(page), text(page))
    write_sample(folder, 'database', results, Format.SQLITE)
    for answer, expected in ((results, 'Accessanalyzer'), (None, 'The report server answered with 503.')):
        server, url = serve(folder, answer)
        try:
            go(page, url + '/database.html')
            check(expected.casefold() in text(page).casefold(), text(page))
            if answer:
                page.click(SETTINGS)
                page.click(entry('Export Exceptions'))
                shown = page.locator(DIALOG).inner_text()
                check('scoutsuite_exceptions_database.js' in shown, 'missing exceptions are not named')
        finally:
            server.shutdown()
            server.server_close()


def run_browser(context, folder):
    asked, errors = [], []

    def guard(route):
        known = route.request.url.startswith(('file:', 'http://127.0.0.1:'))
        asked.extend([] if known else [route.request.url])
        return route.continue_() if known else route.abort()
    context.route('**/*', guard)
    page = context.new_page()
    page.emulate_media(reduced_motion='reduce')
    page.on('pageerror', lambda error: errors.append(str(error)))
    results, other = sample(), hostile()
    url = write_sample(folder, "a b's #1", results).as_uri()
    for step in (addresses, contract, appearance, reduced_motion, print_view, dialogs, narrow, switches):
        step(page, url)
    saved_files(page, url, results, "a b's #1")
    bad = write_sample(folder, 'hostile', other).as_uri()
    hostile_values(page, bad)
    saved_files(page, bad, other, 'hostile')
    equal((asked, errors), ([], []), 'requests to others and errors')
    sources(page, folder, results)


def main():
    from playwright.sync_api import sync_playwright
    from tools.verify_report_e2e import _launch
    run_node()
    with tempfile.TemporaryDirectory(prefix='piarun-frame-', ignore_cleanup_errors=True) as directory, \
            sync_playwright() as playwright:
        context = _launch(playwright, Path(directory) / 'browser')
        try:
            run_browser(context, Path(directory))
        finally:
            context.close()
    print('Report frame checks: PASSED')


if __name__ == '__main__':
    main()
