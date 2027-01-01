"""Portable data for the offline viewer's scan history."""
from pathlib import Path

from piarun.contracts.json_text import COMPACT, dump
from piarun.contracts.payload import read_exceptions
from piarun.report.findings import load_results
from piarun.report.scan_files import FOLDER, ScanFiles


def _companion(results):
    prefix = 'scoutsuite_results_'
    if results.parent.name != FOLDER or not results.stem.startswith(prefix):
        return None
    name = results.stem.removeprefix(prefix)
    if not name:
        return None
    return ScanFiles(results.parent.parent, name).exceptions


def history_json(path):
    """Keep the saved findings and counts, with the matching exception file when available."""
    path = Path(path)
    data = load_results(path)
    companion = _companion(path)
    if companion is not None:
        try:
            data['history_exceptions'] = read_exceptions(companion)
        except FileNotFoundError:
            pass
    return dump(data, COMPACT) + '\n'
