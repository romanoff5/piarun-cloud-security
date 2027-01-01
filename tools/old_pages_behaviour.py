"""What the former pages do in the new frame besides their text: errors, dialogs, colours, lists in parts."""
from tools.finding_page_differences import FINDING_PAGE
from tools.report_frame import DIALOG, SETTINGS, shows_theme, switch_theme


OPEN = """async address => {
    const changed = new Promise(done => addEventListener('hashchange', done, {once: true}))
    location.hash = address
    await changed
    await new Promise(done => setTimeout(done, 100))
    const page = document.querySelector('#report-page')
    return {text: page.innerText, failed: page.querySelector('[role=alert]') !== null}
}"""
HOSTILE = '<img src=x onerror="window.__scoutXss = 1">'


def error_is_shown(page, where):
    """A page that cannot be drawn says so, and the next one works."""
    page.evaluate("window.works = lazyLoadingJson; window.lazyLoadingJson = () => { throw new Error('planted fault') }; 0")
    broken = page.evaluate(OPEN, where[0])
    page.evaluate('window.lazyLoadingJson = window.works; 0')
    if not broken['failed'] or 'planted fault' not in broken['text'] or where[0] not in broken['text']:
        yield f'a page with an error shows {broken}'
    if page.evaluate(OPEN, where[1])['failed']:
        yield 'after a page with an error the next one fails too'


def dialog_is_safe(page, where):
    """A dialog of a former page is the one of the frame, without active content, and closes with its page."""
    page.evaluate("text => showPopup(`<div class='modal-header'><h4 class='modal-title'>Instance</h4></div>"
                  "<div class='modal-body'><p>Details ${text}</p></div>`)", HOSTILE)
    dialog = page.locator(DIALOG)
    if dialog.count() != 1 or 'Instance' not in dialog.inner_text() or 'Details' not in dialog.inner_text():
        yield 'a former page does not open the dialog of the frame'
    page.evaluate(OPEN, where[0])
    if dialog.is_visible():
        yield 'a dialog stays open after its page'
    if page.evaluate('window.__scoutXss') is not None:
        yield 'a hostile text in a dialog ran'


def colours_follow(page, where):
    """The former pages change their colours together with the frame."""
    styles = "name => document.querySelector('link[href^=\"inc-bootstrap/css/bootstrap-\"]').href.includes(name)"
    page.click(SETTINGS)
    for name in ('light', 'dark'):
        switch_theme(page)
        try:  # The styles of the other theme have to load first, which takes a while from a server.
            page.wait_for_function(styles, arg=name, timeout=20000)
        except Exception:
            yield f'the former pages do not have the colours of the {name} theme'
        if not shows_theme(page, name):
            yield f'the frame does not have the colours of the {name} theme'
    page.keyboard.press('Escape')


def parts_change(page, where):
    """Without its declaration a type has the former page again. There, "Next" loads another part from the report server."""
    address = 'services.redshift.regions.id.parameter_groups'
    page.evaluate("type => { window.kept = Piarun.resourceTypes.aws[type]; delete Piarun.resourceTypes.aws[type] }", address)
    before = page.evaluate(OPEN, address)['text']
    page.get_by_role('button', name='Next').click()
    if page.locator('#report-page').inner_text() == before:
        yield '"Next" does not load another part of the list'
    page.evaluate("type => { Piarun.resourceTypes.aws[type] = window.kept }", address)


def problems_of(name, page, where):
    """where: addresses of pages with content. Without declarations the former pages draw the types of AWS again, so these checks
    are about them in every report. An account with fewer than two types has nothing to check."""
    former = [address for address in where if not FINDING_PAGE.fullmatch(address)]
    if len(former) < 2:
        return []
    page.evaluate(OPEN, '')  # OPEN waits for a change of the address.
    found = [f'{name}: {problem}' for check in ([parts_change] if name == 'sqlite' else []) for problem in check(page, former)]
    page.evaluate('window.declared = Piarun.resourceTypes; Piarun.resourceTypes = {}; 0')
    found += [f'{name}: {problem}' for check in (error_is_shown, dialog_is_safe, colours_follow) for problem in check(page, former)]
    page.evaluate('Piarun.resourceTypes = window.declared; 0')
    return found
