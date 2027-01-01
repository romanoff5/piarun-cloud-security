"""Compares the pages of resources and findings in the new frame of the report with the same pages in the former one.

    python -B tools/verify_old_pages.py

Opens every kind of page of synthetic AWS, Azure and Google Cloud reports, from files and from the report server, and compares
the text that a reader sees and the files that are saved. It goes with the former frame (ticket 41, step 9).
"""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import itertools
import json
from pathlib import Path
import re
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ScoutSuite.bridge import report_page  # noqa: E402
from tools.finding_page_differences import FINDING_PAGE, finding_problems  # noqa: E402
from tools.old_page_differences import DRAWN_BY_PIARUN, comparable  # noqa: E402
from tools.old_pages_behaviour import problems_of  # noqa: E402
from tools.report_frame import SERVICE_ROWS, wait_until_loaded  # noqa: E402
from tools.report_server import served  # noqa: E402
from tools.verify_report_e2e import _launch  # noqa: E402

NOTE = re.compile(r' *(The report has no details for this page\.|This part of the list has nothing for this page\. .* other parts\.)')
# This item is a setting that the account does not have. The former file had "null" for it, the new page says that it cannot.
NO_RESOURCE = ('services.iam.findings.iam-password-policy-expiration-threshold.items',)
# Runs in the browser. Opens an address and returns the text that can be seen, and the files of the page without saving them.
READ = """async ([address, save]) => {
    const changed = new Promise(done => addEventListener('hashchange', done, {once: true}))
    const pause = () => new Promise(done => setTimeout(done, 20))
    location.hash = address
    await changed
    const place = document.querySelector('#report-page') ?? document.querySelector('.report-body')
    while (/^Loading the pages/.test(place.innerText)) await pause()
    const text = place.innerText.replace(/\\s+/g, ' ').split('Piarun Cloud Security. Based on')[0].trim()  // The footer.
    const files = {}
    const buttons = save ? [...document.querySelectorAll('main button')] : []
    for (const button of buttons.filter(button => button.checkVisibility())) {
        const format = button.innerText.trim()
        if (!['CSV', 'JSON'].includes(format)) continue
        window.file = null
        button.click()
        const dialog = () => document.querySelector('dialog[open]')
        for (let tries = 0; tries < 50 && !window.file && !dialog(); tries += 1) await pause()
        files[format] = window.file ? [window.file.name, await window.file.content.text()] : ['no file', dialog()?.innerText]
        dialog()?.close()
    }
    return {text, files}
}"""
# A file is caught before the browser saves it, which would take longer than everything else.
CATCH = """
    const files = new Map(), click = HTMLAnchorElement.prototype.click
    URL.createObjectURL = blob => { const url = `blob:${files.size}`; files.set(url, blob); return url }
    HTMLAnchorElement.prototype.click = function () {
        if (files.has(this.href)) window.file = {name: this.download, content: files.get(this.href)}
        else click.call(this)
    }
"""


def views(services):
    """Findings, items, and filters of the results, as they are in the addresses."""
    for service, data in services.items():
        yield f'services.{service}.findings'
        for kind in ('findings', 'filters'):
            for name, found in data.get(kind, {}).items():
                if found.get('items'):
                    yield f'services.{service}.{kind}.{name}.items'


def first(data, names):
    """Names of the first resource behind a path in which "id" stands for any name, or None."""
    if not names:
        return []
    for name in (sorted(data) if names[0] == 'id' else names[:1]):
        below = data.get(name) if isinstance(data, dict) else None
        if isinstance(below, dict) and below and (rest := first(below, names[1:])) is not None:
            return [name, *rest]
    return None


def types(metadata):
    """The path of every resource type in the list of contents."""
    for group in metadata.values():
        for service, sections in group.items():
            tables = [] if service == 'summaries' else [table for table in sections.values() if isinstance(table, dict)]
            yield from (entry['path'] for table in tables for entry in table.values())


def resources(results):
    """Each type with content, and its part for one Region or project."""
    for path in types(results['metadata']):
        found = first(results, path.split('.'))
        if found is not None:
            yield from (path, '.'.join(found)) if 'id' in path.split('.') else (path,)


def addresses(results):
    return list(dict.fromkeys([*views(results['services']), *resources(results)]))


def reports(build, folder):
    """The same report with both frames. Returns their pages."""
    made = []
    for name, new in (('former', False), ('new', True)):
        target = folder / name
        target.mkdir(parents=True)
        with patch.object(report_page, 'NEW_FRAME', new):
            build(target)
        made.append(next(path for path in target.glob('*.html')))
    return made


def differences(name, former, new, where):
    """Problems of each address, one after the other as a reader would open them."""
    stored = former.url.startswith('http')
    yield from (f'{name} {problem}' for problem in finding_problems(former, new, filter(FINDING_PAGE.fullmatch, where), READ))
    for address in itertools.filterfalse(FINDING_PAGE.fullmatch, where):
        # With a database, the former frame saved the resources of every page many times, up to a crash of the browser.
        before, now = former.evaluate(READ, [address, not stored]), new.evaluate(READ, [address, True])
        now['text'] = NOTE.sub('', now['text']).strip()  # The former frame left such a place empty without a word.
        if DRAWN_BY_PIARUN.search(address):
            # The former page has two resources at a time (E-108, 9). tools/verify_resource_pages.py compares with a file.
            if stored:
                continue
            before['text'], now['text'] = comparable(address, before['text'], now['text'])
            before['files'] = now['files'] = None  # tools/verify_resource_files.py compares them, also with odd values.
        for part in ('text',) if stored else ('text', 'files'):
            if before[part] != now[part] and before['text'] and address not in NO_RESOURCE:
                yield f'{name} {address}, {part}:\n  former {str(before[part])[:600]}\n  new    {str(now[part])[:600]}'


def again(name, new, where):
    """A page has the same text when it is opened after other pages than before."""
    texts = {address: new.evaluate(READ, [address, False])['text'] for address in where}
    yield from (f'{name} {address}: another text when it is opened again' for address in where[-2::-1]
                if new.evaluate(READ, [address, False])['text'] != texts[address])


def results_of(page):
    text = next((page.parent / 'scoutsuite-results').glob('scoutsuite_results_*.js')).read_text(encoding='utf-8')
    return json.loads(text.split('\n', 1)[1])


def opened(browser, url, problems):
    page = browser.new_page()
    page.add_init_script(CATCH)
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(
        ('file:', 'http://127.0.0.1:', 'blob:')) else problems.append(f'request to {route.request.url}') or route.abort())
    page.goto(url)
    page.wait_for_selector(SERVICE_ROWS, timeout=60000)
    wait_until_loaded(page, timeout=60000)  # The former report also draws after the table is there.
    return page


def compare(name, pages, where):
    """pages: the files of both reports. Returns the problems."""
    from playwright.sync_api import sync_playwright
    problems = []
    with sync_playwright() as playwright, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile, \
            contextlib.ExitStack() as servers:
        browser = _launch(playwright, profile)
        stored = [next((page.parent / 'scoutsuite-results').glob('*.db'), None) for page in pages]
        urls = [servers.enter_context(served(page)) if data else page.as_uri() for page, data in zip(pages, stored)]
        tabs = [opened(browser, url, problems) for url in urls]
        problems.extend(differences(name, *tabs, where))
        problems.extend(again(name, tabs[1], where))
        problems.extend(problems_of(name, tabs[1], where))
        browser.close()
    return problems


def main():
    from tests.default_output import SCANS
    from tools.appearance.data import write_report
    names = ('iam', 'network', 'databases', 's3', 'empty account', 'azure', 'gcp', 'sqlite')
    with tempfile.TemporaryDirectory(prefix='old-pages-', ignore_cleanup_errors=True) as folder:
        made = {name: reports(build, Path(folder) / name.replace(' ', '-')) for name, build in {
            'appearance': write_report, **{name: SCANS[name] for name in names}}.items()}
        where = {name: addresses(results_of(pages[0])) for name, pages in made.items() if name != 'sqlite'}
        where['sqlite'] = where['databases']  # The same scan.
        with ThreadPoolExecutor(3) as executor:
            found = list(executor.map(lambda name: compare(name, made[name], where[name]), made))
    problems = [problem for part in found for problem in part]
    print(*problems, f'Old pages in the new frame: {sum(map(len, where.values()))} addresses, {len(problems)} problems', sep='\n')
    return bool(problems)


if __name__ == '__main__':
    sys.exit(main())
