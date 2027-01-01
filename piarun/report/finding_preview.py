"""Opt-in Piarun finding pages for a report that uses the Piarun viewer."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from shutil import copyfile

from piarun.contracts.files import Write, replace_files
from piarun.report.page import TARGET, OldPages, write_page
from piarun.report.scan_files import ScanFiles


SOURCE = Path(__file__).with_name('finding_viewer')
SCRIPTS = tuple(f'js/{name}.js' for name in (
    'finding_items', 'finding_model', 'finding_evidence', 'finding_resources', 'finding_pages', 'finding_driver',
))
STYLE = 'css/finding_preview.css'


def _writer(asset: str) -> Write:
    def write(target: Path) -> None:
        copyfile(SOURCE / asset, target)
    return write


def write_finding_preview(files: ScanFiles, old: OldPages) -> Path:
    """Write a report page with the finding preview. The report results are already saved.

    The bridge registers its driver before the preview. The report shell sees the wrapped driver.
    Stage the new assets before publishing the page that uses them. Raises OSError on a write failure.
    """
    writers = {files.folder / TARGET / asset: _writer(asset) for asset in (STYLE, *SCRIPTS)}
    for path in writers:
        path.parent.mkdir(parents=True, exist_ok=True)
    replace_files(writers, frozenset(writers))
    preview = replace(old, styles=(*old.styles, f'{TARGET}/{STYLE}'),
                      scripts=(*old.scripts, *(f'{TARGET}/{asset}' for asset in SCRIPTS)))
    return write_page(files, preview)
