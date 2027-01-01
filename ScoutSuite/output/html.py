import datetime
import os
import re
import shutil
import zipfile
import stat
from pathlib import Path, PurePosixPath

import dateutil.tz

from ScoutSuite import DEFAULT_INCLUDES_DIRECTORY
from ScoutSuite import DEFAULT_REPORT_DIRECTORY, DEFAULT_REPORT_RESULTS_DIRECTORY, DEFAULT_INCLUDES_DIRECTORY
from ScoutSuite import ERRORS_LIST
from ScoutSuite.bridge import report_page
from ScoutSuite.bridge.report_files import ReportFiles
from ScoutSuite.bridge.viewer_files import copy_viewer_files
from ScoutSuite.core.console import print_info, print_exception
from ScoutSuite.core.run_context import get_current_run_context
from ScoutSuite.output.atomic_file import write_text
from ScoutSuite.output.utils import get_filename, prompt_for_overwrite



MAX_REPORT_ARCHIVE_FILES = 2000
MAX_REPORT_ARCHIVE_BYTES = 128 * 1024 * 1024
# @import of an absolute (http, https or protocol-relative) URL in packaged CSS.
REMOTE_CSS_IMPORT = re.compile(
    rb'@import\s+(?:url\(\s*)?["\']?\s*(?:https?:)?//[^;]*;', re.IGNORECASE)


def safe_extract_report_assets(archive, destination):
    """Extract trusted packaged assets only, rejecting links, traversal and zip bombs."""
    root = Path(destination).resolve()
    approved = ('inc-bootstrap/', 'inc-fontawesome/', 'inc-handlebars/',
                'inc-jquery/', 'inc-scoutsuite/')
    total = 0
    infos = archive.infolist()
    if len(infos) > MAX_REPORT_ARCHIVE_FILES:
        raise ValueError('Report asset archive exceeds file count limit')
    for info in infos:
        name = info.filename
        # On Windows ZipInfo normalizes backslashes in filename, but retains
        # the original central-directory name. Reject before normalization.
        raw_name = getattr(info, 'orig_filename', name)
        path = PurePosixPath(name)
        mode = (info.external_attr >> 16) & 0xFFFF
        if (not name or '\\' in raw_name or path.is_absolute() or
                any(part in ('', '.', '..') for part in name.rstrip('/').split('/')) or
                not name.startswith(approved) or
                (mode and stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR))):
            raise ValueError('Invalid report archive member')
        target = root.joinpath(*path.parts)
        if not target.resolve().is_relative_to(root):
            raise ValueError('Report archive member escapes destination')
        total += info.file_size
        if total > MAX_REPORT_ARCHIVE_BYTES:
            raise ValueError('Report asset archive exceeds uncompressed size limit')
        for parent in target.parents:
            if parent == root:
                break
            if parent.is_symlink():
                raise ValueError('Report archive parent is a symlink')
        if target.is_symlink():
            raise ValueError('Report archive destination is a symlink')
    for info in infos:
        target = root.joinpath(*PurePosixPath(info.filename).parts)
        if info.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif info.filename.lower().endswith('.css'):
            # Vendored Bootstrap themes @import Google Fonts. Reports must open
            # offline and never contact third parties, so drop remote imports
            # reproducibly here instead of hand-editing includes.zip.
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(REMOTE_CSS_IMPORT.sub(b'', archive.read(info)))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, open(target, 'wb') as output:
                shutil.copyfileobj(source, output)


class HTMLReport:
    """
    Base HTML report
    """

    def __init__(self, report_name=None, report_dir=None, timestamp=False, exceptions=None, result_format=None):

        self.report_name = report_name
        self.report_name = report_name.replace('/', '_').replace('\\', '_')  # Issue 111
        self.report_dir = report_dir if report_dir else DEFAULT_REPORT_DIRECTORY
        self.current_time = datetime.datetime.now(dateutil.tz.tzlocal())
        self.timestamp = self.current_time.strftime("%Y-%m-%d_%Hh%M%z") if not timestamp else timestamp

        # exceptions = {} if exceptions is None else exceptions
        self.exceptions = exceptions if exceptions else {}
        self.scout_report_data_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'data')
        self.html_data_path = os.path.join(self.scout_report_data_path, 'html')
        self.encoder = ReportFiles(self.report_dir, self.report_name, result_format)

    def get_content_from_folder(self, templates_type):
        contents = ''
        template_dir = os.path.join(self.html_data_path, templates_type)
        template_files = [os.path.join(template_dir, f) for f in sorted(os.listdir(template_dir)) if
                          os.path.isfile(os.path.join(template_dir, f))]
        for filename in template_files:
            try:
                with open('%s' % filename, encoding='utf-8') as f:
                    contents = contents + f.read()
            except Exception as e:
                print_exception(f'Error reading filename {filename}: {e}')
        return contents

    def get_content_from_file(self, filename):
        contents = ''
        template_dir = os.path.join(self.html_data_path, 'conditionals')
        filename = template_dir + filename
        try:
            with open('%s' % filename, encoding='utf-8') as f:
                contents = contents + f.read()
        except Exception as e:
            print_exception(f'Error reading filename {filename}: {e}')
        return contents

    def prepare_html_report_dir(self):
        if not os.path.isdir(self.report_dir):
            os.makedirs(self.report_dir)
        run_results_dir = os.path.join(self.report_dir, DEFAULT_REPORT_RESULTS_DIRECTORY)
        if not os.path.isdir(run_results_dir):
            os.makedirs(run_results_dir)
        # Copy static 3rd-party files
        archive = os.path.join(self.scout_report_data_path, 'includes.zip')
        with zipfile.ZipFile(archive) as zip_ref:
            safe_extract_report_assets(zip_ref, self.report_dir)
        # Copy static files
        inc_scout_dir = os.path.join(self.report_dir, DEFAULT_INCLUDES_DIRECTORY)
        src_inc_scout_dir = os.path.join(self.scout_report_data_path, DEFAULT_INCLUDES_DIRECTORY)
        if os.path.isdir(inc_scout_dir):
            shutil.rmtree(inc_scout_dir)
        shutil.copytree(src_inc_scout_dir, inc_scout_dir)
        copy_viewer_files(inc_scout_dir)


class ScoutReport(HTMLReport):
    """
    Scout HTML report
    """

    def __init__(self, provider, report_name=None, report_dir=None, timestamp=False, exceptions=None,
                 result_format='json'):
        exceptions = {} if exceptions is None else exceptions
        self.provider = provider
        self.result_format = result_format

        super().__init__(report_name, report_dir, timestamp, exceptions, result_format)

    def save(self, config, exceptions, force_write=False, debug=False, read_now=None):
        self.prepare_html_report_dir()
        context = get_current_run_context()
        errors = self.encoder.errors_behind_results(context.errors if context is not None else ERRORS_LIST, read_now)
        self.encoder.save(config, exceptions, errors, lambda path: self._may_write(path, force_write), debug)
        return self.create_html_report(force_write)

    @staticmethod
    def _may_write(path, force_write):
        print_info(f'Saving data to {path}')
        return prompt_for_overwrite(path, force_write)

    def create_html_report(self, force_write):
        if report_page.NEW_FRAME:
            return report_page.create(self.encoder.files, self.provider, lambda page: prompt_for_overwrite(page, force_write))
        contents = ''
        # Use the script corresponding to the result format
        contents += self.get_content_from_file('/%s_format.html' % self.result_format)
        # Use all scripts under html/partials/
        contents += self.get_content_from_folder('partials')
        contents += self.get_content_from_folder('partials/%s' % self.provider)
        # Use all scripts under html/summaries/
        contents += self.get_content_from_folder('summaries')
        contents += self.get_content_from_folder('summaries/%s' % self.provider)
        new_file, first_line = get_filename('REPORT', self.report_name, self.report_dir)
        print_info('Creating %s' % new_file)
        if prompt_for_overwrite(new_file, force_write):
            with open(os.path.join(self.html_data_path, 'report.html'), encoding='utf-8') as template:
                page = template.read()
            for placeholder, text in (
                    ('CONTENTS', contents),
                    ('RESULTS', self._relative_name('RESULTS')),
                    ('EXCEPTIONS', self._relative_name('EXCEPTIONS')),
                    ('SQLITE JS', f'{DEFAULT_INCLUDES_DIRECTORY}/sqlite.js')):
                page = page.replace(f'<!-- {placeholder} PLACEHOLDER -->', text)
            write_text(new_file, page)
        return new_file

    def _relative_name(self, file_type):
        return get_filename(file_type, self.report_name, self.report_dir, relative_path=True)[0]
