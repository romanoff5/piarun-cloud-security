"""Saves and loads the data of a report with the writer and reader of piarun. The page is made elsewhere."""
from collections.abc import Mapping
from pathlib import Path

from piarun.contracts.json_text import COMPACT, dump
from piarun.contracts.payload import read_bare_payload, read_exceptions, read_payload
from piarun.contracts.plain import plain
from piarun.report.scan_files import READABLE, Content, Format, ScanFiles, write_scan


# Fields of a provider that are in its report. Every field that a provider has must be here or in NOT_REPORTED.
REPORTED = frozenset((
    'account_id', 'all_projects', 'all_subscriptions', 'collection_status', 'environment', 'folder_id', 'last_run', 'metadata',
    'organization_id', 'original_containers', 'partition', 'programmatic_execution', 'project_id', 'provider_code',
    'provider_name', 'report_schema_version', 'result_format', 'service_groups', 'service_list', 'services',
    'services_from_earlier_run', 'sg_map', 'subnet_map', 'subscription_ids'))
# Secrets, the name of a local profile, a path of this computer, and a Python class. A leading underscore means internal.
NOT_REPORTED = frozenset(('credentials', 'profile', 'metadata_path', 'services_config'))


def fields_of(source):
    """The fields for the report of a provider, or of the results of an earlier scan.

    A saved report can have more fields than this version knows. They stay in it when it is evaluated again."""
    fields = source if isinstance(source, Mapping) else vars(source)
    return {name: value for name, value in fields.items() if name not in NOT_REPORTED and not name.startswith('_')}


class ReportFiles:
    """The data files of one report."""

    def __init__(self, folder, name, result_format='json'):
        self.files = ScanFiles(Path(folder), name, Format.SQLITE if result_format == 'sqlite' else Format.JAVASCRIPT)

    def load_from_file(self, kind):
        """RESULTS of an earlier scan, schema 0 or 1, or its EXCEPTIONS."""
        return {'RESULTS': read_payload, 'EXCEPTIONS': read_exceptions}[kind](getattr(self.files, kind.lower()))

    def save(self, source, exceptions, errors, may_write, debug=False):
        """All files or none. may_write: is asked for each path, and a file that it refuses stays as it is."""
        write_scan(self.files, Content(fields_of(source), exceptions, list(errors)), READABLE if debug else None, may_write)


def load_exceptions(path):
    """{service: {rule: [item path]}} of the file that a user names."""
    return read_exceptions(Path(path))


def load_saved_results(path):
    """The results in a .js, .db or .json file that a user names."""
    return read_bare_payload(Path(path))


def comparable_text(value):
    """The same text for the same value, whether it comes from the scan or from a saved report."""
    return dump(plain(value, []), COMPACT)
