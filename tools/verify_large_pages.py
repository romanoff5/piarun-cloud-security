"""Long lists in a browser: 2,500 resources and a finding with 2,500 items, from a file and from the report server.

Only one page of a list is in the document. So the check goes through all pages and compares them with the results: every item once
and in order. Counts, search and files have to be about everything and not about the open page. No request leaves this computer.
"""
import contextlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # Exercise this checkout, not an older installed wheel.

from playwright.sync_api import sync_playwright  # noqa: E402

from piarun.report.scan_files import Format  # noqa: E402
from tests.pages import findings, long_lists as data  # noqa: E402
from tests.pages.finding_browser import browser_for, open_report  # noqa: E402
from tools.report_server import served  # noqa: E402


MOST_ELEMENTS = 12000  # Of 2,500 resources without pages there would be more than 100,000.
DETAILS, LIST = '.resource-details > .pager', '.resource-tools .pager'
KEYS = "nodes => nodes.map(node => /q-\\d{5}/.exec(node.textContent)[0])"


def equal(found, expected, what):
    if found != expected:
        raise AssertionError(f'{what}: {str(found)[:300]} instead of {str(expected)[:300]}')


def _open(page, url, address, marker):
    page.goto(f'{url}#{address}')
    page.locator(marker).first.wait_for()


def _status(page, pager):
    return page.locator(pager).first.locator('[role=status]').inner_text()


def _all_pages(page, pager, items):
    """The keys on every page, with the button of the keyboard: it must keep the focus until the last page."""
    found = page.locator(items).evaluate_all(KEYS)
    button = page.locator(pager).first.get_by_role('button', name='Next')
    button.focus()
    while button.is_enabled():
        page.keyboard.press('Enter')
        found += page.locator(items).evaluate_all(KEYS)
    return found


def _few_elements(page):
    number = page.evaluate("document.querySelectorAll('*').length")
    assert number < MOST_ELEMENTS, f'{number} elements'


def _resources(page, url):
    _open(page, url, data.TYPE, '.resource-details article')
    keys = [key for _, key in data.names()]
    equal(page.locator('.resource-all .badge').inner_text(), str(data.TOTAL), 'the count')
    equal(_status(page, DETAILS), f'1–100 of {data.TOTAL:,}', 'the first page')
    _few_elements(page)
    equal(_all_pages(page, DETAILS, '.resource-details article'), keys, 'all pages')
    equal(_status(page, LIST), f'{data.TOTAL - 99:,}–{data.TOTAL:,} of {data.TOTAL:,}', 'the last page of the names')
    equal(page.evaluate("document.activeElement.textContent"), 'First', 'the focus after the last page')
    page.locator(DETAILS).first.get_by_role('button', name='First').click()
    page.evaluate(f"() => {{ for (let n = 0; n < 60; n++) document.querySelector('{DETAILS} button:nth-of-type(3)').click() }}")
    equal(_status(page, DETAILS), f'{data.TOTAL - 99:,}–{data.TOTAL:,} of {data.TOTAL:,}', 'many clicks at once')


def _search(page):
    field = page.get_by_label('Search resources')
    field.fill(data.NEEDLE.upper())
    equal((_status(page, DETAILS), page.locator('.resource-details article').evaluate_all(KEYS)), ('1–1 of 1', ['q-00149']), 'the search')
    equal(page.locator('.resource-group').count(), 1, 'Regions without a match')
    equal(page.locator('.resource-all .badge').inner_text(), str(data.TOTAL), 'the count of a search')
    field.fill('no queue has this')
    equal(page.locator('.resource-details > p').inner_text(), 'No resources match this search.', 'a search without a match')
    equal(_status(page, DETAILS), '0 of 0', 'an empty page')
    field.fill('')
    page.locator('.hide-group').first.click()
    equal(_status(page, DETAILS), '1–100 of 150', 'a hidden Region')
    page.get_by_role('link', name='Show all').click()
    equal(_status(page, DETAILS), f'1–100 of {data.TOTAL:,}', '"Show all"')


def _places(page, url):
    _open(page, url, data.TYPE.replace('id', 'eu-west-1'), '.resource-details article')
    equal(_status(page, DETAILS), '1–100 of 150', 'one Region')
    equal(len(_all_pages(page, DETAILS, '.resource-details article')), 150, 'all pages of one Region')
    address = f'services.sqs.regions.eu-central-1.queues.q-01234.view'
    _open(page, url, address, '.resource-details article')
    equal(page.locator('.resource-details article').evaluate_all(KEYS), ['q-01234'], 'one resource')
    equal(page.locator(f'.resource-links a[href="#{address}"]').count(), 1, 'the open resource in the list of names')
    equal(page.locator(DETAILS).count(), 0, 'pages of one resource')


def _file(page, url):
    _open(page, url, data.TYPE, '.resource-details article')
    page.get_by_label('Search resources').fill(data.NEEDLE)
    with page.expect_download() as started:
        page.locator('[data-save=json]').click()
    saved = json.loads(Path(started.value.path()).read_text(encoding='utf-8'))
    equal([(row['Region'], row['arn'][-7:]) for row in saved], data.names(), 'the file')


def _finding(page, url):
    _open(page, url, findings.ITEMS[1:], '.finding-checked-item')
    pager, items = '.finding-details .pager', '.finding-checked-item'
    equal(_status(page, pager), f'1–100 of {data.TOTAL:,}', 'the first items')
    _few_elements(page)
    equal(_all_pages(page, pager, '.finding-item-header h4'), [key for _, key in data.names()], 'all items')
    page.get_by_label('Search checked items').fill('eu-west-1.queues.q-00149')
    equal((_status(page, pager), page.locator(items).count()), ('1–1 of 1', 1), 'the search for an item')
    page.get_by_label('Item outcome').select_option('secure')
    equal(_status(page, pager), '0 of 0', 'a search and a filter together')


def _checked(context, url):
    page, problems = open_report(context, url)
    with contextlib.closing(page):
        page.set_default_timeout(20000)
        _resources(page, url)
        _search(page)
        _places(page, url)
        _file(page, url)
        _finding(page, url)
        equal(page.evaluate('Boolean(globalThis.findingInjected)'), False, 'a name that is a script')
        equal(problems, [], 'errors and requests to others')


def main():
    with tempfile.TemporaryDirectory(prefix='piarun-large-pages-', ignore_cleanup_errors=True) as directory, sync_playwright() as playwright:
        home, results = Path(directory), data.results()
        with contextlib.closing(browser_for(playwright, home / 'browser', 'light')) as context:
            for stored in Format:
                report = findings.written(home / stored.value, results, stored=stored, preview=True)
                with served(report) if stored == Format.SQLITE else contextlib.nullcontext(report.as_uri()) as url:
                    _checked(context, url)
                print(f'Long lists, results as {stored.value}: {data.TOTAL:,} resources and items PASSED', flush=True)


if __name__ == '__main__':
    main()
