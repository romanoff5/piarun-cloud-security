"""Browser checks of the report's design contract: contrast, names, reflow, keyboard and focus.

Called by tools/verify_report_e2e.py on its synthetic report, or alone:

    python -B tools/verify_report_design.py REPORT.html

This is not a full WCAG audit. It measures text contrast against composited backgrounds in both
themes, control names and target sizes, page overflow at the supported widths, and the keyboard
paths through the sidebar, the settings menu and a dialog.
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

WIDTHS = (1440, 1280, 1024, 768, 720, 390)  # 720 is 1440 at 200% zoom.
FINDING = '#list-secretsmanager-secret-policy-public button.finding'
GEAR = 'a.dropdown-toggle:has(i.fa-cog)'
PAGES = (  # name, fragment, selector to wait for, selector to click
    ('dashboard', '', '#last_run .service-status', None),
    ('history', '', '#scout-history-toggle', '#scout-history-toggle'),
    ('finding', '#services.secretsmanager.findings', FINDING, FINDING),
    ('incomplete', '#services.accessanalyzer.findings', '#list-accessanalyzer-not-configured', None),
    ('resource', '#services.elbv2.findings.elbv2-internet-facing-alb-without-waf.items', 'text=Origin exposure:', None),
    ('settings', '', GEAR, GEAR),
)
AUDIT = r'''() => {
    const canvas = document.createElement('canvas').getContext('2d', {willReadFrequently: true})
    const rgba = color => {
        canvas.clearRect(0, 0, 1, 1); canvas.fillStyle = color; canvas.fillRect(0, 0, 1, 1)
        const d = canvas.getImageData(0, 0, 1, 1).data
        return [d[0], d[1], d[2], d[3] / 255]
    }
    const over = (top, under) => top.slice(0, 3).map((v, i) => v * top[3] + under[i] * (1 - top[3]))
    const linear = v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4
    const luminance = c => c.slice(0, 3).map(v => linear(v / 255))
        .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0)
    const background = element => {
        const layers = []
        for (let e = element; e; e = e.parentElement) {
            const c = rgba(getComputedStyle(e).backgroundColor)
            layers.push(c)
            if (c[3] === 1) break
        }
        return layers.reverse().reduce((under, layer) => over(layer, under), [255, 255, 255])
    }
    const visible = e => e.checkVisibility({visibilityProperty: true, opacityProperty: true}) && e.getClientRects().length
    const name = e => (e.id ? '#' + e.id + ' ' : '') + e.tagName.toLowerCase() +
        ' "' + (e.textContent || '').trim().slice(0, 40) + '"'
    const problems = new Set()
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    while (walker.nextNode()) {
        const e = walker.currentNode.parentElement
        if (!walker.currentNode.data.trim() || !e) continue
        if (/^(SCRIPT|STYLE|OPTION)$/.test(e.tagName) || !visible(e)) continue
        const style = getComputedStyle(e)
        const bg = background(e)
        const a = luminance(over(rgba(style.color), bg)), b = luminance(bg)
        const ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05)
        const size = parseFloat(style.fontSize)
        const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700)
        if (ratio < (large ? 3 : 4.5)) problems.add('contrast ' + ratio.toFixed(2) + ' ' + name(e))
    }
    for (const e of document.querySelectorAll('button, a[href], input, select, summary')) {
        if (!visible(e) && e.type !== 'checkbox') continue
        const labelled = (e.getAttribute('aria-labelledby') || '').split(' ')
            .map(id => id && document.getElementById(id)).filter(Boolean)
        const text = [e.textContent, e.getAttribute('aria-label'), e.title, ...labelled.map(l => l.textContent),
            ...Array.from(e.labels || []).map(l => l.textContent)].join('').trim()
        // A link to another resource takes its name from the scan; the fixture's security group has no GroupId.
        if (!text && e.dataset.scoutAction !== 'showObject') problems.add('no name ' + (e.className || e.outerHTML.slice(0, 80)))
        const box = e.getBoundingClientRect()
        if (e.matches('button, .nav-entry, .dropdown-item, input:not([type=checkbox])') && visible(e) &&
                Math.min(box.width, box.height) < 24) {
            problems.add('target below 24px ' + name(e))
        }
    }
    for (const e of document.querySelectorAll('button, .badge, h1, h2, h3, dt, dd')) {
        if (!visible(e) || getComputedStyle(e).display === 'inline') continue
        if (e.scrollWidth > e.clientWidth + 2) problems.add('clipped ' + name(e))
    }
    return [...problems]
}'''


def _open(page, url, fragment, ready, click):
    page.goto('about:blank')  # A change of fragment alone would keep the state of the previous view.
    page.goto(url + fragment)
    page.locator(ready).first.wait_for(state='attached', timeout=8000)
    page.wait_for_selector('#please-wait-modal', state='hidden', timeout=8000)
    if click:
        page.locator(click).first.click(timeout=4000)
        page.wait_for_timeout(120)


def design_problems(context, url):
    """Return the list of broken design rules for the synthetic report at ``url``."""
    problems = []

    def check(condition, message):
        if not condition:
            problems.append('design: ' + message)

    page = context.new_page()
    page.emulate_media(reduced_motion='reduce')
    for theme in ('dark', 'light'):
        page.goto(url)
        page.evaluate("theme => localStorage.setItem('dark_theme_enabled', String(theme === 'dark'))", theme)
        for name, fragment, ready, click in PAGES:
            page.set_viewport_size({'width': WIDTHS[0], 'height': 900})
            _open(page, url, fragment, ready, click)
            for width in WIDTHS:
                page.set_viewport_size({'width': width, 'height': 900})
                overflow = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
                check(overflow <= 0, '%s %s %d: page overflows by %dpx' % (name, theme, width, overflow))
                if width in (WIDTHS[0], WIDTHS[-1]):
                    for problem in page.evaluate(AUDIT):
                        check(False, '%s %s %d: %s' % (name, theme, width, problem))
            if name == 'settings':
                box = page.locator('.nav-tools .dropdown-menu.show').bounding_box()
                check(box and box['x'] >= 0 and box['x'] + box['width'] <= WIDTHS[-1] and box['y'] + box['height'] <= 900,
                      'settings menu is outside the %dpx screen: %s' % (WIDTHS[-1], box))

    # The dashboard cards add up the columns below them.
    page.evaluate("localStorage.removeItem('dark_theme_enabled')")
    page.set_viewport_size({'width': WIDTHS[0], 'height': 900})
    _open(page, url, *PAGES[0][1:])
    cards = dict(page.eval_on_selector_all('.metric', "els => els.map(e => [e.querySelector('dt').textContent.trim(), "
                                                      "Number(e.querySelector('dd').textContent)])"))
    rows = page.eval_on_selector_all('#last_run tbody tr', "els => els.map(r => [...r.querySelectorAll('td.num')]"
                                                           ".map(c => Number(c.textContent)))")
    expected = dict(zip(('Resources', 'Rules', 'Findings', 'Checks'), map(sum, zip(*rows))), Services=len(rows))
    check(cards == expected, 'dashboard cards %s do not match the table %s' % (cards, expected))

    # Keyboard: skip link, sidebar disclosure, settings menu, dialog and the way back.
    def active(expression='id'):
        return page.evaluate('document.activeElement.' + expression)
    page.keyboard.press('Tab')
    check(active() == 'skip-to-content', 'the first Tab stop is not the skip link: %r' % active())
    page.keyboard.press('Enter')
    check(active() == 'section_title-h2' and '#' not in page.url, 'the skip link does not reach the title')
    group = '#security_navbar > .nav-toggle'
    page.focus(group)
    page.keyboard.press('Enter')
    check(page.get_attribute(group, 'aria-expanded') == 'true' and page.is_visible('#security_navbar .nav-services'),
          'a sidebar group does not open from the keyboard')
    page.focus(GEAR)
    page.keyboard.press('Enter')
    page.keyboard.press('ArrowDown')
    check(active('textContent.trim()') == 'Execution Details', 'the settings menu ignores the arrow keys')
    page.keyboard.press('Enter')
    page.wait_for_selector('#modal-container.show', timeout=5000)
    page.wait_for_function("document.getElementById('modal-container').contains(document.activeElement)", timeout=5000)
    check(not page.is_visible('.nav-tools .dropdown-menu'), 'the settings menu stays open behind a dialog')
    label = page.get_attribute('#modal-container', 'aria-labelledby')
    check(label and page.locator('#' + label).inner_text() == 'Execution Details', 'the dialog has no name')
    page.keyboard.press('Escape')
    page.wait_for_selector('body:not(.modal-open)', timeout=5000)  # The last step of closing, right before focus returns.
    check(page.evaluate("s => document.activeElement.matches('.dropdown-toggle') && "
                        "!!document.activeElement.querySelector('.fa-cog')", None), 'focus is lost when the dialog closes')

    # The page in view is marked in the sidebar and in the breadcrumb.
    page.goto(url + '#services.secretsmanager.findings')
    page.locator(FINDING).wait_for(timeout=5000)
    check(page.locator('.nav-tree [aria-current]').get_attribute('href') == '#services.secretsmanager.findings',
          'the open service is not current in the sidebar')
    check(page.locator('#report-breadcrumb').inner_text().split('/') == ['Dashboard', 'Secrets Manager'],
          'breadcrumb: %r' % page.locator('#report-breadcrumb').inner_text())

    # Filters say what they show, and every finding has its status as a word.
    page.locator('#finding-title-danger >> visible=true').click()
    bar = page.locator('.finding-toolbar >> visible=true')
    check(bar.locator('[aria-pressed="true"]').inner_text().strip() == 'Danger', 'the active filter is not marked')
    check(bar.locator('.finding-count').inner_text() == '1 of 4 shown', 'count: ' + bar.locator('.finding-count').inner_text())
    page.locator('#finding-title-review >> visible=true').click()
    check(page.locator('.finding-empty >> visible=true').count() == 1, 'an empty filter result has no message')
    words = page.eval_on_selector_all('.finding_items .finding-title', "els => els.filter(e => !e.querySelector('.badge')"
                                                                       "?.textContent.trim()).length")
    check(words == 0, '%s findings show their status by colour only' % words)

    # Print: light surfaces at the paper's width, also when the report is dark.
    page.set_viewport_size({'width': 794, 'height': 900})
    page.emulate_media(media='print', reduced_motion='reduce')
    try:  # The new media type reaches computed styles with the next frame.
        page.wait_for_function("getComputedStyle(document.body).backgroundColor === 'rgb(244, 246, 243)'", timeout=2000)
    except Exception:
        check(False, 'the report prints dark')
    check(page.evaluate('document.documentElement.scrollWidth') <= 794, 'the printed page is cut off')
    check(not page.is_visible('.sidebar'), 'the sidebar is printed')
    page.emulate_media(media='screen', reduced_motion='reduce')
    page.set_viewport_size({'width': WIDTHS[0], 'height': 900})

    # The account switch was wired to a function that did not exist.
    account = '#account_id'
    check(not page.is_visible(account), 'the account ID shows outside the dashboard by default')
    page.click(GEAR)
    page.check('#scout_display_account_id_on_all_pages', force=True)
    check(page.is_visible(account), 'the account switch does nothing')
    page.goto(url + '#services.guardduty.findings')
    check(page.is_visible(account), 'the account switch is lost on the next page')
    page.close()
    return problems


def main():
    from playwright.sync_api import sync_playwright
    from tools.verify_report_e2e import _launch
    with tempfile.TemporaryDirectory(prefix='scoutsuite-design-', ignore_cleanup_errors=True) as directory, \
            sync_playwright() as playwright:
        context = _launch(playwright, Path(directory) / 'browser')
        context.route('**/*', lambda route: route.continue_() if route.request.url.startswith('file:') else route.abort())
        problems = design_problems(context, Path(sys.argv[1]).resolve().as_uri())
        context.close()
    print('\n'.join(problems) or 'Report design checks: PASSED')
    raise SystemExit(bool(problems))


if __name__ == '__main__':
    main()
