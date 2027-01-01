"""Measure reports of 300, 1,500 and 6,000 synthetic resources, and fail if one is slower or larger than its budget.

Each size is scanned and evaluated in a process of its own, behind the guard of the offline tests. A browser then opens the
report from file://, filters the findings of a service, and lists the items of the largest finding, a page of 100 at a time. Any other request fails.
The limits and their reasons are in tests/contract/budgets.py and docs/pci/PCI-02/BUDGETS.md.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # Exercise this checkout, not an older installed wheel.

from tools.finding_page import COUNT, SEARCH  # noqa: E402
from tools.report_frame import SERVICE_ROWS, wait_until_loaded  # noqa: E402

LARGEST = 'ec2-running-instance-detailed-monitoring-disabled-review'  # Flags every instance.
# The items on the open page of the list, and the number that the controls of a long list name.
SHOWN = """(() => {
    const items = [...document.querySelectorAll('.finding-checked-item')].filter(item => item.offsetParent !== null).length
    const total = document.querySelector('.finding-page .pager [role=status]')?.textContent.split(' of ')[1].replaceAll(',', '')
    return items === Math.min(100, Number(total ?? items)) ? Number(total ?? items) : 0
})()"""


def measure_scanner(resources, folder, runs):
    """The part that runs in a child process. Prints the values as the last line."""
    from tests.offline import OfflineGuard
    OfflineGuard().install()
    from tests.contract.budgets import measure
    print(json.dumps(measure(resources, folder, runs)))


def _scanner_values(resources, folder, runs):
    isolated = ['-I'] if sys.flags.isolated else []
    command = [sys.executable, *isolated, '-B', '-W', 'ignore', __file__, '--measure', str(resources),
               '--folder', str(folder), '--runs', str(runs)]
    finished = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True)
    return json.loads(finished.stdout.splitlines()[-1])


def _seconds(action):
    start = time.perf_counter()
    action()
    return time.perf_counter() - start


def _open_report(page, url):
    page.goto(url)
    page.wait_for_selector(SERVICE_ROWS)
    wait_until_loaded(page, timeout=180000)


def _filter_findings(page, wanted):
    page.locator(SEARCH).fill(wanted)
    page.locator(f'{COUNT}:has-text("1 of ")').wait_for()


def measure_browser(context, report, items, runs):
    """Seconds for opening the report, filtering findings, and listing all items of the largest finding."""
    values, url = {'open': [], 'search': [], 'list': []}, report.resolve().as_uri()
    for _ in range(runs):
        page = context.new_page()
        page.set_default_timeout(180000)
        values['open'].append(_seconds(lambda: _open_report(page, url)))
        page.goto(url + '#services.ec2.findings')
        page.wait_for_selector(SEARCH)
        values['search'].append(_seconds(lambda: _filter_findings(page, 'detailed monitoring')))
        values['list'].append(_seconds(lambda: _list_items(page, url, items)))
        page.close()
    return values


def _list_items(page, url, items):
    page.goto(f'{url}#services.ec2.findings.{LARGEST}.items')
    page.wait_for_function(f'{SHOWN} >= {items}', timeout=180000)


def _measure_all(sizes, runs, directory):
    from playwright.sync_api import sync_playwright
    from tools.verify_report_e2e import _launch
    measured, other = {}, []
    for size in sizes:
        measured[size] = _scanner_values(size, directory / str(size), runs)
    with sync_playwright() as playwright:
        context = _launch(playwright, directory / 'browser')
        context.on('request', lambda request: request.url.startswith('file:') or other.append(request.url))
        for size in sizes:
            report = next((directory / str(size)).glob('*.html'))
            measured[size].update(measure_browser(context, report, size // 6, runs))
        browser = context.browser.version if context.browser else 'installed browser'
        context.close()
    return measured, [f'Request to {url}' for url in other], browser


def _print_table(measured, browser):
    print(f'{platform.platform()}, {os.cpu_count()} processors, Python {platform.python_version()}, {browser}')
    names = list(next(iter(measured.values())))
    print('| Resources | ' + ' | '.join(names) + ' |\n|---:|' + '---:|' * len(names))
    for size, rows in measured.items():
        cells = [f'{statistics.median(values):.2f}' + (f' ({min(values):.2f}-{max(values):.2f})' if len(values) > 1 else '')
                 for values in rows.values()]
        print(f'| {size} | ' + ' | '.join(cells) + ' |', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--sizes', type=int, nargs='+', default=[300, 1500, 6000])
    parser.add_argument('--measure', type=int, help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.measure:
        return measure_scanner(args.measure, args.folder, args.runs)
    from tests.contract.budgets import over_budget
    with tempfile.TemporaryDirectory(prefix='report-budgets-', ignore_cleanup_errors=True) as directory:
        measured, problems, browser = _measure_all(args.sizes, args.runs, Path(directory))
    _print_table(measured, browser)
    problems += over_budget(measured)
    for problem in problems:
        print('BUDGET FAILED: ' + problem, flush=True)
    raise SystemExit(bool(problems))


if __name__ == '__main__':
    os.environ.setdefault('PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD', '1')
    main()
