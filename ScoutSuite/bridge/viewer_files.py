"""Puts our own styles and scripts, which are in piarun, where today's page of a report looks for them."""
from pathlib import Path
import shutil

import piarun.report


SOURCE = Path(piarun.report.__file__).with_name('viewer')
# Name in piarun/report/viewer: name in the folder of the report. By name, because the new viewer adds files of its own there.
STYLES = ('components', 'dashboard', 'findings', 'history', 'icons', 'modal', 'print', 'scoutsuite-dark', 'scoutsuite-light',
          'shell', 'tokens')
FILES = {
    **{f'css/{name}.css': f'css/{name}.css' for name in STYLES},
    'js/navigation.js': 'navigation.js', 'js/scan_history.js': 'scan_history.js', 'favicon.ico': 'favicon.ico'}


def copy_viewer_files(folder):
    """folder: the one with the styles and scripts of the report. It exists and has a folder css."""
    for source, target in FILES.items():
        shutil.copyfile(SOURCE / source, Path(folder) / target)
