"""How the frame of the HTML report looks and what its dialogs and files have in them, for tools/verify_report_frame.py."""
import csv
import io
from pathlib import Path

from tools.report_frame import (
    BACKGROUND, BREADCRUMB, CLOSE, DIALOG, MENU, SETTINGS, SIDEBAR, entry, group, shows_theme, switch_theme)
from tools.verify_report_design import AUDIT, WIDTHS

PRODUCT = ' · Piarun Cloud Security report'
VIEWS = {  # name: (address, what to click)
    'dashboard': ('', ()), 'history': ('', ('#scout-history-toggle',)), 'settings': ('', (SETTINGS,)),
    'sidebar': ('#services.elbv2.findings', (group('Security'), group('GuardDuty'))), 'unread': ('#services.iam.findings', ()),
    'unknown': ('#nonsense', ()), 'execution': ('', (SETTINGS, entry('Execution Details'))),
    'resources': ('', (SETTINGS, entry('Resources Details'))), 'about': ('', (SETTINGS, entry('About Piarun Cloud Security')))}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def equal(found, expected, message=''):
    check(found == expected, f'{message}: {found!r} instead of {expected!r}')


def go(page, url, address=''):
    page.goto('about:blank')
    page.goto(url + address)
    page.wait_for_function("document.querySelector('h1').textContent || document.querySelector('[role=alert]')")


def title(page, name):
    page.wait_for_function('name => document.title === name', arg=name + PRODUCT, timeout=3000)
    equal(page.locator('h1').inner_text(), name, 'heading')


def text(page):
    return page.locator('#report-page').inner_text()


def appearance(page, url):
    """Contrast, names, sizes and width of each view in both themes."""
    found = set()
    for theme in BACKGROUND:
        page.goto(url)
        page.evaluate("dark => localStorage.setItem('dark_theme_enabled', String(dark))", theme == 'dark')
        for name, (address, clicks) in VIEWS.items():
            page.set_viewport_size({'width': WIDTHS[0], 'height': 900})
            go(page, url, address)
            for selector in clicks:
                page.click(selector)
            for width in WIDTHS:
                page.set_viewport_size({'width': width, 'height': 900})
                excess = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
                found |= {f'{name} {theme} {width}: {problem}' for problem in page.evaluate(AUDIT)}
                check(excess <= 0, f'{name} {theme} {width}: the page is {excess}px too wide')
    check(not found, '\n'.join(sorted(found)))


def reduced_motion(page, url):
    """Without motion, the colours of a theme are there at once, also on a slow computer."""
    page.emulate_media(reduced_motion='reduce')
    page.goto(url)
    page.evaluate("localStorage.setItem('dark_theme_enabled', 'false')")
    cpu = page.context.new_cdp_session(page)
    cpu.send('Emulation.setCPUThrottlingRate', {'rate': 6})
    for _ in range(5):
        go(page, url)
        moving, problems = page.evaluate('document.getAnimations().length'), page.evaluate(AUDIT)
        check(not moving and not problems, f'reduced motion: {moving} transitions run, {problems}')
    cpu.detach()  # The end of the session is the end of the slow processor.


def print_view(page, url):
    page.evaluate("localStorage.setItem('dark_theme_enabled', 'true')")
    go(page, url)
    page.set_viewport_size({'width': 794, 'height': 900})
    page.emulate_media(media='print')
    page.wait_for_function('colour => getComputedStyle(document.body).backgroundColor === colour', arg=BACKGROUND['light'])
    check(not page.is_visible(SIDEBAR) and page.evaluate('document.documentElement.scrollWidth') <= 794, 'print')
    page.emulate_media(media='screen')
    page.set_viewport_size({'width': WIDTHS[0], 'height': 900})


def shown_theme(page):
    return next(theme for theme in BACKGROUND if shows_theme(page, theme, timeout=500))


def open_dialog(page, name):
    page.click(SETTINGS)
    page.click(entry(name))
    page.wait_for_selector(f'role=dialog[name="{name}"]', timeout=3000)
    return page.locator(DIALOG)


def dialogs(page, url):
    """Three ways to close a dialog. The focus is inside while it is open and goes back to the button."""
    go(page, url)
    for close in (lambda: page.keyboard.press('Escape'), lambda: page.click(CLOSE), lambda: page.mouse.click(5, 450)):
        dialog = open_dialog(page, 'About Piarun Cloud Security')
        for _ in range(8):
            page.keyboard.press('Tab')
            check(not page.evaluate("!!document.activeElement.closest('.app-shell')"), 'the focus leaves the dialog')
        close()
        dialog.wait_for(state='hidden', timeout=3000)
        page.wait_for_function("document.activeElement.textContent === 'Settings'", timeout=3000)


def narrow(page, url):
    """The list of services opens over the page, and choosing a page closes it."""
    page.set_viewport_size({'width': WIDTHS[-1], 'height': 900})
    go(page, url)
    check(not page.is_visible(group('Security')), 'the list is open at the start')
    for selector in (MENU, group('Security'), group('GuardDuty'), SIDEBAR + ' >> [href="#services.guardduty.findings"]'):
        page.click(selector)
    title(page, 'GuardDuty Dashboard')
    check(not page.is_visible(group('Security')), 'the list stays open over the page')
    equal(page.locator(BREADCRUMB).inner_text().split('/'), ['Dashboard', 'GuardDuty'], 'breadcrumb')
    page.set_viewport_size({'width': WIDTHS[0], 'height': 900})


def switches(page, url):
    """The theme is kept. The account is on the dashboard, and elsewhere only if the reader wants it."""
    go(page, url)
    page.click(SETTINGS)
    before = shown_theme(page)
    switch_theme(page)
    page.reload()
    check(shows_theme(page, next(theme for theme in BACKGROUND if theme != before)), 'the theme is lost')
    go(page, url, '#services.guardduty.findings')
    account = 'main >> text=000000000000'
    check(not page.is_visible(account), 'the account is on every page')
    page.click(SETTINGS)
    page.get_by_role('checkbox', name='Account ID on all pages').check(force=True)
    check(page.is_visible(account), 'the account switch does nothing')
    page.evaluate("location.hash = 'services.eks.findings'")
    title(page, 'EKS Dashboard')
    check(page.is_visible(account), 'the account is lost on the next page')


def _saved(page, click):
    with page.expect_download(timeout=5000) as download:
        click()
    return download.value.suggested_filename, Path(download.value.path()).read_text(encoding='utf-8')


def saved_files(page, url, results, name):
    """The rows of a dialog and of its file are the same (W3). A value that a spreadsheet would run is text."""
    go(page, url)
    dialog = open_dialog(page, 'Resources Details')
    shown = [row.split('\t') for row in dialog.locator('tbody').inner_text().splitlines()]
    file, content = _saved(page, lambda: dialog.locator('role=button[name="CSV"]').click())
    equal(file, 'findings_summary.csv')
    equal(list(csv.reader(io.StringIO(content))), [['Service', 'Resource', '#'], *shown], 'rows')
    page.keyboard.press('Escape')

    def choose(text):
        page.click(SETTINGS)
        page.click(entry(text))
    file, content = _saved(page, lambda: choose('Export Summary'))
    rows = list(csv.reader(io.StringIO(content)))
    equal((file, rows[0]), ('summary.csv', ['Service', 'Description', 'Affected resources', 'Risk level']), 'summary')
    equal(len(rows) - 1, sum(len(service.get('findings', {})) for service in results['services'].values()), 'findings')
    check(not any(value[:1] in '=+-@' for row in rows for value in row if value), 'a formula in the summary')
    file, content = _saved(page, lambda: choose('Export Exceptions'))
    equal(file, f'exceptions-{name}.json')
    check(content.startswith('exceptions = \n{') and '"rule"' in content, content)
