"""Compares every AWS page of the former report with that of piarun.report (ticket 42), in an installed browser.

    python -B tools/verify_page_fields.py [part of the path of a type ...]

Requirements: tests/data/page-fields.json, and the words of the former page in their order. tools/page_words.py has the known
differences. Also values of a wrong form, and hostile ones, on every page. Synthetic reports only.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from piarun.report.resource_types import read_declarations  # noqa: E402
from tests.pages.fields import BROWSERS, example, recorded, reports  # noqa: E402
from tools.page_words import lost_words  # noqa: E402
from tools.resource_page_checks import HOSTILE, read_scripts, text_of  # noqa: E402
from tools.storage_page_values import ALL_HOSTILE, MALFORMED  # noqa: E402
from tools.verify_old_pages import opened, results_of  # noqa: E402
from tools.verify_report_e2e import _launch  # noqa: E402

FOREIGN = """[typeof window.__scoutXss, document.querySelectorAll('#report-page :is(img, script)').length,
    [...document.querySelectorAll('#report-page a')].filter(a => !a.getAttribute('href').startsWith('#')).length]"""
NOT_OPEN = "document.querySelectorAll('#report-page details > summary:only-child').length"


def shown_before(path):
    """The fields that a reader could find on the former page."""
    fields = recorded().get(path, {})
    return sorted({*fields.get('shown', []), *fields.get('closed', [])})


def lost_fields(path, needed, found):
    """What the former page shows and the new one does not, and what is not even in "All fields"."""
    yield from (f'{path}: the page lost {name}' for name in needed if found.get(name) != 'page')
    yield from (f'{path}: {name} is nowhere' for name, place in found.items() if place == 'missing')


def hostile(tab, path, names):
    """Every text and name of this resource is hostile. The page may have them as text only."""
    tab.evaluate(ALL_HOSTILE, [names, HOSTILE])
    text_of(tab, path if '.'.join(names) == path else '.'.join([*names, 'view']))
    tab.evaluate("document.querySelectorAll('#report-page details').forEach(part => { part.open = true })")
    tab.wait_for_function(f'{NOT_OPEN} === 0')
    if HOSTILE not in tab.locator('#report-page article').first.inner_text():
        yield f'{path}: the hostile value is missing'
    if (foreign := tab.evaluate(FOREIGN)) != ['undefined', 0, 0]:
        yield f'{path}: a hostile value became a part of the page: {foreign}'


def problems_of(page, examples):
    """The differences for these types of one report. examples: {type: names of a resource}."""
    from playwright.sync_api import sync_playwright
    problems, found = [], []
    with sync_playwright() as playwright, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        browser = _launch(playwright, profile)
        tab = opened(browser, page.as_uri(), problems)
        read_scripts(tab)
        for path, names in examples.items():
            needed = shown_before(path)
            found += lost_fields(path, needed, tab.evaluate('newFieldsOf', [path, names, needed]))
            found += (f'{path}: the page lost the words "{words}"' for words in lost_words(path, *tab.evaluate('bothPages', path)))
            found += (f'{path}: does not say the odd value {odd}' for odd in tab.evaluate(MALFORMED, [path, names]))
        found += [problem for path, names in examples.items() for problem in hostile(tab, path, names)]
        browser.close()
    return found + [f'a request to others: {problem}' for problem in problems]


def work_of(folder, types):
    """(file of a report, {type: names}) for each browser. Each type comes from the first report that has it."""
    known = set()
    for page in reports(folder):
        results = results_of(page)
        examples = {path: names for path in types if path not in known and (names := example(results, path))}
        known |= examples.keys()
        yield from ((page, dict(part)) for start in range(BROWSERS) if (part := list(examples.items())[start::BROWSERS]))


def main(wanted):
    types = [path for path in read_declarations()['aws'] if not wanted or any(part in path for part in wanted)]
    with tempfile.TemporaryDirectory(prefix='page-fields-', ignore_cleanup_errors=True) as folder:
        work = list(work_of(Path(folder), types))
        with ThreadPoolExecutor(BROWSERS) as executor:
            found = [line for part in executor.map(lambda job: problems_of(*job), work) for line in part]
    number = sum(len(examples) for _, examples in work)
    print(*found, f'Page fields: {number} of {len(types)} types have content, {len(found)} problems', sep='\n')
    return int(bool(found) or not number)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
