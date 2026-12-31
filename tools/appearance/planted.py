"""Proof that the comparison works: changes planted into the open report must be found, and two equal runs must be equal.

This runs with every comparison, because the offline guard of pytest allows no browser.
"""
from tools.appearance.compare import difference
from tools.appearance.views import VIEWS, WIDTHS, open_view, photograph

VIEW = 'dashboard'
# One step of one colour, one pixel and one small icon: the smallest changes that must not pass.
CHANGES = {
    'a changed colour': '.metric { background-color: color-mix(in srgb, var(--panel), var(--lime) 3%) !important; }',
    'a moved element': '#section_title-h2 { position: relative; left: 1px; }',
    'a missing icon': '#scout-history-toggle .ui-icon { visibility: hidden; }',
}


def _photo(context, report, style=''):
    page = context.new_page()
    open_view(page, report, VIEWS[VIEW], WIDTHS[0])
    if style:
        page.add_style_tag(content=style)
    image = photograph(page, VIEWS[VIEW])
    page.close()
    return image


def verdicts(first, second, changed, compare):
    """What is wrong with the comparison. changed: {name of the change: image}."""
    found = compare(first, second)
    problems = [f'self-test: two equal runs differ: {found.text}'] if found else []
    return problems + [f'self-test: {name} was not found' for name, image in changed.items() if not compare(first, image)]


def problems(program, settings, report, new_context):
    from playwright.sync_api import sync_playwright

    from tools.appearance.environment import launch
    result = []
    with sync_playwright() as playwright:
        browser = launch(playwright, program, settings)
        tool = browser.new_page()
        for theme in ('dark', 'light'):
            context = new_context(browser, theme)
            first, second = _photo(context, report), _photo(context, report)
            changed = {f'{name} ({theme})': _photo(context, report, style) for name, style in CHANGES.items()}
            result += verdicts(first, second, changed, lambda *images: difference(tool, *images))
        browser.close()
    return result
