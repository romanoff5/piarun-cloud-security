"""Puts the pages of resources and findings of the former report into the page that piarun.report writes.

They stay until PCI-07 and PCI-09A to PCI-10D have replaced them. The browser side is inc-scoutsuite/old_pages.js.
"""
from pathlib import Path

from ScoutSuite.core import console
from piarun.report.page import OldPages, write_page
from piarun.report.scan_files import Format, ScanFiles


# The switch of ticket 41, step 8: whether a scan writes the page of piarun.report or that of the former report.
NEW_FRAME = False

HTML = Path(__file__).resolve().parents[1] / 'output/data/html'
OWN = 'inc-scoutsuite'
# Partials of the former frame: sidebar, menus, dialogs and footer. The new one has its own.
LEFT_OUT = frozenset(('about_scoutsuite.html', 'last_run_details.html', 'metadata.html', 'report_footer.html', 'resources_details.html'))
# Read before the styles of the viewer. The second file is replaced with the theme.
STYLES = ('inc-bootstrap/css/bootstrap.min.css', 'inc-bootstrap/css/bootstrap-dark.min.css', f'{OWN}/css/finding-status.css')
LATE_STYLES = (f'{OWN}/css/old-pages.css',)  # Parts of it change what the styles of the viewer say, so it comes after them.
# The templates run code while the browser reads them, so these are in the page before them and not deferred.
LIBRARIES = ('inc-jquery/jquery.min.js', 'inc-handlebars/handlebars.min.js', 'inc-bootstrap/js/bootstrap.min.js', *(
    f'{OWN}/{name}.js' for name in ('report_sanitizer', 'scoutsuite', 'pagination', 'provider', 'helpers', 'rule_text')))
BRIDGE = (f'{OWN}/old_files.js', f'{OWN}/old_pages.js')
MARKER = {Format.JAVASCRIPT: 'json_format', Format.SQLITE: 'sqlite_format'}  # The scripts look for an element with this id.


def _templates(provider):
    """Every partial and summary that this provider needs, in the order of the former report."""
    folders = [HTML / kind / part for kind in ('partials', 'summaries') for part in ('', provider)]
    return [path.read_text(encoding='utf-8') for folder in folders for path in sorted(folder.iterdir())
            if path.is_file() and path.name not in LEFT_OUT]


def old_pages(provider, stored):
    """provider: its code, as in the results. Nothing of a scan is in it, only files of this package."""
    libraries = [*LIBRARIES, *([f'{OWN}/sqlite.js'] if stored is Format.SQLITE else [])]
    return OldPages(STYLES, BRIDGE, '\n'.join((
        *(f'<link rel="stylesheet" href="{path}">' for path in LATE_STYLES),
        f'<span id="{MARKER[stored]}" hidden></span>', (HTML / 'old_pages.html').read_text(encoding='utf-8'),
        *(f'<script src="{path}"></script>' for path in libraries), *_templates(provider))))


def create(files: ScanFiles, provider, may_write):
    """Write the page of a report with the results in these files, and return its path. The former styles and scripts are beside it
    already. may_write: asks the user whether a page that exists may be replaced."""
    page = str(files.page)
    console.print_info(f'Creating {page}')
    if may_write(page):
        write_page(files, old_pages(provider, files.stored))
    return page
