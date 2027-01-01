"""Compatibility imports for the scan command and saved report tools."""
import os

from piarun.contracts.item_identity import KEY_VERSION, add_item_keys, counterpart, element_name, item_key, steps
from piarun.report.compare import (
    CHANGED, CHANGES, COMPARISON_SCHEMA, FIRST_ASSESSED, NEW, NOT_ASSESSABLE, NOW_EXCEPTED,
    RESOLVED, SHARED_COLLECTION, UNCHANGED, compare_results as compare_saved_results)
from piarun.report.finding_exports import FORMATS, PROVIDER_NAMES, to_csv, to_jsonl, to_ocsf, to_sarif
from piarun.report.findings import (
    COLUMNS, EXCEPTED, FLAGGED, NOT_ASSESSED, ROW_SCHEMA, UNKNOWN, finding_rows, load_results, region_of)
from piarun.report.history import history_json
from piarun.report.run_differences import engine_of, warnings_about


__all__ = [
    'CHANGED', 'CHANGES', 'COLUMNS', 'COMPARISON_SCHEMA', 'EXCEPTED', 'FIRST_ASSESSED', 'FLAGGED', 'FORMATS',
    'KEY_VERSION', 'NEW', 'NOT_ASSESSABLE', 'NOT_ASSESSED', 'NOW_EXCEPTED', 'PROVIDER_NAMES', 'RESOLVED', 'ROW_SCHEMA',
    'SHARED_COLLECTION', 'UNCHANGED', 'UNKNOWN', 'add_item_keys', 'compare_results', 'counterpart', 'element_name',
    'engine_of', 'finding_rows', 'history_json', 'item_key', 'load_results', 'region_of', 'steps', 'to_csv', 'to_jsonl',
    'to_ocsf', 'to_sarif', 'warnings_about',
]


def compare_results(before, after):
    if before.get('provider_code') == 'aws' and os.environ.get('PIARUN_LEGACY_REPORT_EXPORTS') == '1':
        from ScoutSuite.providers.aws.provider import AWSProvider
        return compare_saved_results(before, after, scope_aliases=AWSProvider.COLLECTION_SCOPE_ALIASES)
    return compare_saved_results(before, after)
