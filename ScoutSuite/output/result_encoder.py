import datetime
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from dateutil import tz
from sqlitedict import SqliteDict

from ScoutSuite import DEFAULT_REPORT_DIRECTORY
from ScoutSuite.core.console import print_info, print_warning
from ScoutSuite.output.atomic_file import replacing, write_text
from ScoutSuite.output.utils import get_filename, prompt_for_overwrite
from ScoutSuite.output.safe_sqlite import decode_sqlite_value, encode_sqlite_value


# Only RESULTS payloads carry a schema version. Exceptions and error files retain
# their historical shapes to preserve existing reader/UI compatibility.
RESULTS_SCHEMA_VERSION = 1
_PRIVATE_ATTRIBUTES = frozenset({
    'credentials', 'profile', 'metadata_path', 'services_config',
    'session', '_session',
})


class UnsupportedReportVersion(ValueError):
    """The report cannot be interpreted by this reader without migration."""


def prepare_results(config):
    """Produce a versioned, sanitized copy; never edit provider state."""
    result = ScoutResultEncoder.to_dict(config)
    if not isinstance(result, dict):
        raise TypeError('RESULTS payload must be a mapping')
    result = {key: value for key, value in result.items()
              if key not in _PRIVATE_ATTRIBUTES}
    result['report_schema_version'] = RESULTS_SCHEMA_VERSION
    return result


def validate_results(payload):
    """Accept unversioned legacy RESULTS, reject unsupported future schemas."""
    if not isinstance(payload, dict):
        raise UnsupportedReportVersion('RESULTS payload must be an object')
    version = payload.get('report_schema_version', 0)
    if type(version) is not int or version not in (0, RESULTS_SCHEMA_VERSION):
        raise UnsupportedReportVersion('Unsupported RESULTS schema version: ' + str(version))
    return payload


class ScoutJsonEncoder(json.JSONEncoder):
    """Deterministic JSON conversion without modifying original provider objects."""

    def default(self, value):
        if isinstance(value, (datetime.datetime, datetime.date)):
            # Preserve historical date representation for existing report readers.
            return str(value)
        if isinstance(value, (set, frozenset)):
            return sorted(value, key=lambda item: str(item))
        try:
            attributes = vars(value)
        except TypeError:
            return super().default(value)
        # Never use delattr: a second report or programmatic caller may still
        # require these attributes. Avoid exposing private SDK clients as well.
        return {key: item for key, item in attributes.items()
                if key not in _PRIVATE_ATTRIBUTES and not key.startswith('_')}


class ScoutResultEncoder:
    extension = None  # None: the usual extension of the file type.

    def __init__(self, report_name=None, report_dir=None, timestamp=None):
        self.report_name = report_name
        if self.report_name:
            self.report_name = report_name.replace('/', '_').replace('\\', '_')  # Issue 111
        self.report_dir = report_dir if report_dir else DEFAULT_REPORT_DIRECTORY
        self.current_time = datetime.datetime.now(tz.tzlocal())
        self.timestamp = self.current_time.strftime("%Y-%m-%d_%Hh%M%z") if not timestamp else timestamp

    @staticmethod
    def to_dict(config):
        return json.loads(json.dumps(config, separators=(',', ': '), sort_keys=True,
                                     allow_nan=False, cls=ScoutJsonEncoder))

    def save_to_file(self, content, file_type, force_write, debug):
        """Replace a file of the report completely, or leave it as it was and raise the error.

        Returns False if the user keeps an existing file.
        """
        path, first_line = get_filename(file_type, self.report_name, self.report_dir, file_extension=self.extension)
        print_info('Saving data to %s' % path)
        payload = prepare_results(content) if file_type == 'RESULTS' else self.to_dict(content)
        if not prompt_for_overwrite(path, force_write):
            print_warning('Kept the existing file %s' % path)
            return False
        self._write(path, payload, first_line, debug)
        return True


class SqlLiteEncoder(ScoutResultEncoder):
    extension = 'db'

    def load_from_file(self, config_type, config_path=None):
        if not config_path:
            config_path, _ = get_filename(config_type, self.report_name, self.report_dir,
                                          file_extension='db')
        if not os.path.isfile(config_path):
            raise FileNotFoundError(config_path)
        # Not with SqliteDict, whose reader keeps the file open on Windows, so that nobody can replace it.
        with closing(sqlite3.connect(Path(config_path).resolve().as_uri() + '?mode=ro', uri=True)) as connection:
            rows = connection.execute('SELECT key, value FROM unnamed ORDER BY rowid')
            payload = {key: decode_sqlite_value(value) for key, value in rows}
        return validate_results(payload) if config_type == 'RESULTS' else payload

    @staticmethod
    def _write(path, payload, first_line, debug):
        with replacing(path) as temporary:
            with closing(SqliteDict(temporary, encode=encode_sqlite_value, decode=decode_sqlite_value)) as database:
                for key, value in payload.items():
                    database[key] = value
                database.commit()
            with closing(sqlite3.connect(temporary)) as connection:
                keys = {key for key, in connection.execute('SELECT key FROM unnamed')}
                if keys != set(payload) or connection.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                    raise OSError(f'{path} was not written completely')


class JavaScriptEncoder(ScoutResultEncoder):
    """
    Reader/Writer for JS and JSON files
    """

    def load_from_file(self, file_type, file_path=None, first_line=None):
        if not file_path:
            file_path, first_line = get_filename(file_type, self.report_name, self.report_dir)
        with open(file_path, encoding='utf-8') as f:
            json_payload = f.readlines()
            if first_line:
                json_payload.pop(0)
            json_payload = ''.join(json_payload)
        payload = json.loads(json_payload)
        return validate_results(payload) if file_type == 'RESULTS' else payload

    @staticmethod
    def _write(path, payload, first_line, debug):
        text = json.dumps(payload, indent=4 if debug else None, separators=(',', ': '), sort_keys=True, allow_nan=False)
        write_text(path, (first_line + '\n' if first_line else '') + text + '\n')
