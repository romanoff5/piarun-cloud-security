"""Use an installed browser with synthetic file and loopback report URLs only."""
from urllib.parse import urlsplit

from playwright.sync_api import Error


NETWORK_FLAGS = ['--disable-background-networking', '--disable-component-update', '--no-first-run',
                 '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']


def browser_for(playwright, folder, theme):
    unavailable = []
    for channel in ('chrome', 'msedge'):
        try:
            context = playwright.chromium.launch_persistent_context(
                str(folder / channel), channel=channel, headless=True, viewport={'width': 1280, 'height': 850},
                args=NETWORK_FLAGS, proxy={'server': 'http://127.0.0.1:9', 'bypass': '127.0.0.1'})
            context.add_init_script(f"localStorage.setItem('dark_theme_enabled', '{str(theme == 'dark').lower()}')")
            return context
        except Error as error:
            unavailable.append(f'{channel}: {str(error).splitlines()[0]}')
    raise RuntimeError('No installed offline Chromium available. ' + ' '.join(unavailable))


def permitted(url, port):
    addr = urlsplit(url)
    if addr.scheme == 'file':
        return not addr.netloc
    return addr.scheme == 'http' and addr.hostname == '127.0.0.1' and addr.port == port


def open_report(context, url):
    page, problems = context.new_page(), []
    port = urlsplit(url).port
    page.route('**/*', lambda route: route.continue_() if permitted(route.request.url, port)
               else problems.append('external request') or route.abort())
    page.on('pageerror', lambda error: problems.append(str(error)))
    return page, problems
