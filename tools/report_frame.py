"""How the browser checks find the frame of the report: by role, name and text, as a reader or a screen reader does.

No id or class of a page is used, so the same checks judge any frame that looks and works the same. What is inside a page, such
as a finding, is not part of the frame.
"""
SETTINGS = 'role=button[name="Settings"]'
FILTERS = 'role=button[name="Filters"]'
MENU = 'role=button[name="Services"]'  # Only on narrow screens.
SIDEBAR = 'role=navigation[name="Report"]'
BREADCRUMB = 'role=navigation[name="Breadcrumb"]'
CURRENT = SIDEBAR + ' >> [aria-current]'
SERVICE_ROWS = 'role=table[name="Results by service"] >> tbody tr'  # A row for each service of the dashboard.
DIALOG = ':is([role=dialog], dialog):visible'
CLOSE = DIALOG + ' >> role=button[name="Close"]'
SETTINGS_LIST = ':is(ul, [role=menu]):has(:text-is("Execution Details"):visible) >> nth=-1'  # The innermost one.
# Colours of docs/design/DESIGN_SYSTEM.md as the browser gives them, and the border of a badge.
BACKGROUND = {'dark': 'rgb(23, 28, 32)', 'light': 'rgb(244, 246, 243)'}
DARK_BADGES = {
    'danger': ('rgb(59, 37, 41)', 'solid'), 'warning': ('rgb(60, 53, 36)', 'solid'), 'good': ('rgb(38, 55, 42)', 'solid'),
    'incomplete': ('rgb(41, 49, 56)', 'dashed'), 'notused': ('rgb(41, 49, 56)', 'dashed')}
ROWS = '''rows => rows.map(row => {
    const last = row.lastElementChild, badge = last.firstElementChild || last, style = getComputedStyle(badge)
    return {text: row.innerText.replace(/\\s+/g, ' ').trim(), badge: [style.backgroundColor, style.borderTopStyle]}
})'''


def group(name):
    """The button of a group or a service in the sidebar."""
    return f'{SIDEBAR} >> role=button[name="{name}"]'


def entry(name):
    """An entry of the open settings menu."""
    return f'text="{name}" >> visible=true'


def rows_of(page):
    """Text of each row of the dashboard, with the colour and the border of its badge."""
    return page.eval_on_selector_all(SERVICE_ROWS, ROWS)


def wait_until_loaded(page, timeout=8000):
    """While the report loads, a dialog says so."""
    page.wait_for_selector(DIALOG, state='hidden', timeout=timeout)


def close_dialog(page):
    page.click(CLOSE)
    page.wait_for_selector(DIALOG, state='hidden', timeout=5000)


def shows_theme(page, name, timeout=5000):
    """Whether the page gets the background of this theme. The styles of another theme are a file that has to load first."""
    shown = 'colour => getComputedStyle(document.body).backgroundColor === colour'
    try:
        page.wait_for_function(shown, arg=BACKGROUND[name], timeout=timeout)
    except Exception:  # Only the time limit: the caller says what is wrong.
        return page.evaluate(shown, BACKGROUND[name])
    return True


def switch_theme(page):
    """Use the switch in the open settings menu."""
    box = page.get_by_role('checkbox', name='Dark theme')
    box.set_checked(not box.is_checked(), force=True)
