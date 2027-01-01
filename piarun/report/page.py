"""The page of a report, NAME.html, and the files of the viewer beside it."""
from __future__ import annotations

import dataclasses
import html
from pathlib import Path
import shutil
from string import Template
from urllib.parse import quote

from piarun.contracts.files import Write, replace_files
from piarun.report import resource_types
from piarun.report.scan_files import FOLDER, Format, ScanFiles


SOURCE = Path(__file__).with_name('viewer')
TEMPLATE = 'page.html'
TARGET = 'inc-piarun'  # Beside the page. Reports of one folder share it.
LICENSES = 'inc-scoutsuite/licenses'
STATUS_GLYPHS = 'inc-fontawesome/css/all.min.css'  # A bundled library with the font of the status icons.
ICON = 'favicon.ico'
# In the order in which the browser reads them.
STYLES = tuple(f'css/{name}.css' for name in (
    'base', 'tokens', 'icons', 'components', 'modal', 'shell', 'dashboard', 'findings', 'finding_pages', 'resources', 'history', 'frame',
    'print'))
SCRIPTS = tuple(f'js/{name}.js' for name in (
    'theme', 'names', 'dom', 'results', 'stored_results', 'navigation_model', 'address', 'status', 'csv', 'declarations',
    'resource_data', 'resource_values', 'resource_others', 'resource_fields', 'resource_tables', 'resource_sections', 'pager', 'resource_list',
    'resource_view', 'resource_page', 'resource_files', 'finding_items', 'finding_model', 'finding_evidence', 'finding_resources',
    'finding_files', 'finding_pages', 'finding_driver', 'pages', 'navigation', 'sidebar', 'dashboard', 'menus', 'dialogs', 'coverage',
    'settings', 'about', 'scan_history', 'start'))
RESOURCE_TYPES = 'js/resource_types.js'  # Made from the declarations. One file, whatever their number.


@dataclasses.dataclass(frozen=True, slots=True)
class OldPages:
    """What the pages need that the viewer does not draw itself yet. It comes from the bridge, and nobody looks into it here.

    styles, scripts: addresses relative to the page, read before those of the viewer. markup: trusted HTML from the package.
    Values of a scan never belong in it.
    """

    styles: tuple[str, ...] = ()
    scripts: tuple[str, ...] = ()
    markup: str = ''


def _address(path: str) -> str:
    """A path relative to the page as the value of an attribute. A name can have any character that a file name can have."""
    return html.escape(quote(path, errors='surrogateescape'))


def _scripts(files: ScanFiles, old: OldPages) -> list[str]:
    # The report server hands out no data as a script: every website could read it from there.
    data = [] if files.stored is Format.SQLITE else [files.results, files.exceptions]
    return [*(f'{FOLDER}/{path.name}' for path in data), *old.scripts, *(f'{TARGET}/{name}' for name in (RESOURCE_TYPES, *SCRIPTS))]


def page_text(files: ScanFiles, old: OldPages = OldPages()) -> str:
    """The page. It names the files of the data and has no value of the scan in it."""
    styles = [STATUS_GLYPHS, *old.styles, *(f'{TARGET}/{name}' for name in STYLES)]
    return Template((SOURCE / TEMPLATE).read_text(encoding='utf-8')).substitute(
        stored=files.stored.value, licenses=LICENSES, old_pages=old.markup,
        styles='\n'.join(f'<link rel="stylesheet" href="{_address(path)}">' for path in styles),
        scripts='\n'.join(f'<script defer src="{_address(path)}"></script>' for path in _scripts(files, old)))


def _copy(source: Path) -> Write:
    def write(target: Path) -> None:
        shutil.copyfile(source, target)
    return write


def _text(content: bytes) -> Write:
    def write(target: Path) -> None:
        target.write_bytes(content)
    return write


def write_page(files: ScanFiles, old: OldPages = OldPages()) -> Path:
    """Write the page and the files of the viewer into the folder of the report: all or none of them. Raises OSError."""
    writers: dict[Path, Write] = {files.folder / TARGET / name: _copy(SOURCE / name) for name in (ICON, *STYLES, *SCRIPTS)}
    writers[files.folder / TARGET / RESOURCE_TYPES] = _text(resource_types.script())
    packaged = frozenset(writers)
    writers[files.page] = _text(page_text(files, old).encode('utf-8'))  # Last, so a new page never has old files beside it.
    for path in writers:
        path.parent.mkdir(parents=True, exist_ok=True)
    replace_files(writers, packaged)
    return files.page
