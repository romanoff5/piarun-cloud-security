"""The views of the HTML report that are photographed, and how to reach each one.

A view is a kind of page. The pages of single resource types share the layout of "resource" and "resource-list"; their
fields are checked by other tests.
"""
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).resolve().parents[2] / 'tests/appearance'
THEMES = ('dark', 'light')
WIDTHS = (1440, 768, 390)
HEIGHT = 900
GEAR = 'a.dropdown-toggle:has(i.fa-cog)'
FILTERS = 'a.dropdown-toggle:has(i.ui-icon-filter)'
FINDING = '#list-secretsmanager-secret-policy-public'
HISTORY = '#scout-history-'


class View(NamedTuple):
    fragment: str  # Part of the address behind the file name.
    ready: str  # Selector to wait for.
    steps: tuple = ()  # (action, selector, value) in order; see _step.
    whole: bool = True  # The whole page. False: only the screen, for menus and dialogs, which stay in place.


def _click(*selectors):
    return tuple(('click', selector, None) for selector in selectors)


def _dialog(entry):
    return View('', GEAR, _click(GEAR, f'a.dropdown-item:has-text("{entry}")'), whole=False)


VIEWS = {
    'dashboard': View('', '#last_run .service-status'),
    'navigation': View('#services.elbv2.findings', '.nav-current',
                       (('click if shown', '#nav-menu-toggle', None), *_click('#security_navbar > .nav-toggle')), whole=False),
    'findings': View('#services.secretsmanager.findings', FINDING),
    'finding-details': View('#services.secretsmanager.findings', FINDING, _click(FINDING + ' button.finding')),
    'findings-incomplete': View('#services.accessanalyzer.findings', '#list-accessanalyzer-not-configured'),
    'findings-empty': View('#services.secretsmanager.findings', FINDING, _click('#finding-title-review >> visible=true')),
    'resource': View('#services.elbv2.findings.elbv2-internet-facing-alb-without-waf.items', 'text=Origin exposure:'),
    'resource-list': View('#services.awslambda.regions.id.functions', 'text=synthetic-fn'),
    'regions': View('#services.guardduty.regions', 'text=GuardDuty status:'),
    'attack-surface': View('#services.elbv2.external_attack_surface', 'text=Open ports'),
    'attack-surface-group': View('#service_groups.compute.summaries.external_attack_surface', 'text=Open ports'),
    'history': View('', HISTORY + 'toggle', (
        *_click(HISTORY + 'toggle'), ('files', HISTORY + 'files', ('earlier.json', 'later.json')),
        ('select', HISTORY + 'before', '1'), ('select', HISTORY + 'after', '2'))),
    'filters-menu': View('', FILTERS, _click(FILTERS), whole=False),
    'settings-menu': View('', GEAR, _click(GEAR), whole=False),
    'dialog': _dialog('Execution Details'),
    'dialog-resources': _dialog('Resources Details'),
    'dialog-about': _dialog('About Piarun Cloud Security'),
}


def image_name(view, theme, width):
    return f'{view}-{theme}-{width}.png'


def expected_images():
    return {image_name(view, theme, width) for view in VIEWS for theme in THEMES for width in WIDTHS}


def set_theme(context, theme):
    """The report reads its theme from the storage of the browser when it opens."""
    context.add_init_script("localStorage.setItem('dark_theme_enabled', '%s')" % str(theme == 'dark').lower())


def _step(page, action, selector, value):
    target = page.locator(selector).first
    if action == 'files':
        target.set_input_files([str(DATA / name) for name in value])
        page.wait_for_function('([id, count]) => document.querySelector(id).options.length === count',
                               arg=[HISTORY + 'before', len(value) + 1], timeout=8000)
    elif action == 'select':
        target.select_option(value, timeout=4000)
    elif action == 'click' or target.is_visible():
        target.click(timeout=4000)


def open_view(page, report, view, width):
    """Open one view of a report on an empty page and do its steps."""
    page.set_viewport_size({'width': width, 'height': HEIGHT})
    page.emulate_media(reduced_motion='reduce')
    page.goto(report.resolve().as_uri() + view.fragment)
    page.locator(view.ready).first.wait_for(state='attached', timeout=8000)
    page.wait_for_selector('#please-wait-modal', state='hidden', timeout=8000)
    for action, selector, value in view.steps:
        _step(page, action, selector, value)
    page.evaluate('document.fonts.ready.then(() => null)')


def photograph(page, view, attempts=10):
    """A PNG image of the open view, taken when two in a row are equal."""
    before = None
    for _ in range(attempts):
        page.wait_for_timeout(100)
        image = page.screenshot(full_page=view.whole, animations='disabled', caret='hide')
        if image == before:
            return image
        before = image
    raise RuntimeError('the view does not come to rest')
