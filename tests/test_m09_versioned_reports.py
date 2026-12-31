"""M09-A: results schema, deterministic writing that leaves the provider as it is, and readers of schema 0."""
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlitedict import SqliteDict

from piarun.contracts import SchemaError
from ScoutSuite.bridge.report_files import ReportFiles, load_saved_results
from ScoutSuite.output.safe_sqlite import decode_sqlite_value
from ScoutSuite.output.utils import get_filename
from tests.fixtures import ROOT


FORMATS = pytest.mark.parametrize('result_format, extension', [('json', 'js'), ('sqlite', 'db')])


def synthetic_provider():
    return SimpleNamespace(
        provider_code='aws', service_list=['ec2'],
        services={'ec2': {
            'findings': {'ec2-instance-imdsv1-enabled': {
                'items': ['ec2.regions.us-east-1.vpcs.vpc-a.instances.i-a.imds_v2_status'],
                'flagged_items': 1, 'assessment_status': 'incomplete',
                'evaluation_summary': {'version': 1, 'counts': {
                    'secure': 0, 'insecure': 1, 'unknown': 1,
                    'not_applicable': 0}}}},
            'filters': {'saved-filter': {'items': []}}}},
        collection_status={'version': 1, 'status': 'partial',
                           'complete': False, 'issues': [{
                               'status': 'partial', 'scope': 'ec2',
                               'reason_code': 'RuleEvidenceUnknown'}]},
        credentials='SYNTHETIC_SECRET_NEVER_PUBLISH',
        profile='SYNTHETIC_PROFILE_PRIVATE',
        metadata_path='SYNTHETIC_PRIVATE_PATH',
        services_config={'sensitive': 'SYNTHETIC_PRIVATE_CONFIG'},
        last_run=datetime(2026, 11, 1, tzinfo=timezone.utc),
    )


def save(folder, result_format, source, exceptions=None, errors=()):
    files = ReportFiles(folder, 'synthetic', result_format)
    files.save(source, exceptions or {}, errors, lambda _: True)
    return files


@FORMATS
def test_writing_keeps_the_provider_and_omits_sensitive_fields(tmp_path, result_format, extension):
    provider = synthetic_provider()
    original = dict(vars(provider))
    result = save(tmp_path, result_format, provider).load_from_file('RESULTS')
    assert vars(provider) == original and not hasattr(provider, 'report_schema_version')
    assert not {'credentials', 'profile', 'metadata_path', 'services_config'} & set(result)
    for path in (tmp_path / 'scoutsuite-results').iterdir():
        assert b'SYNTHETIC_' not in path.read_bytes()
    assert result['report_schema_version'] == 1
    assert result['collection_status'] == original['collection_status']
    assert result['services'] == original['services']


@FORMATS
def test_a_mapping_with_a_secret_stays_as_it_is(tmp_path, result_format, extension):
    original = {**vars(synthetic_provider()), 'services': {}}
    before = dict(original)
    assert 'credentials' not in save(tmp_path, result_format, original).load_from_file('RESULTS')
    assert original == before


@FORMATS
def test_the_name_of_the_file_and_the_same_bytes_twice(tmp_path, result_format, extension):
    save(tmp_path, result_format, synthetic_provider())
    name, first_line = get_filename('RESULTS', 'synthetic', str(tmp_path), file_extension=extension)
    with open(name, 'rb') as file:
        content = file.read()
    assert content.startswith(b'SQLite format 3\0' if extension == 'db' else first_line.encode() + b'\n')
    save(tmp_path, result_format, synthetic_provider())
    with open(name, 'rb') as file:
        assert file.read() == content


def test_the_report_server_reads_the_new_database(tmp_path):
    save(tmp_path, 'sqlite', synthetic_provider())
    path, _ = get_filename('RESULTS', 'synthetic', str(tmp_path), file_extension='db')
    with SqliteDict(path, flag='r', decode=decode_sqlite_value) as database:
        assert 'credentials' not in database
        assert database['services'] == synthetic_provider().services


def test_legacy_unversioned_js_and_sqlite_are_readable(tmp_path):
    value = load_saved_results(ROOT / 'tests/data/report-golden/aws-v0-results.js')
    assert 'report_schema_version' not in value
    assert value['services']['iam']['findings']['iam-root-account-no-mfa']['flagged_items'] == 1

    path = tmp_path / 'old.db'
    with SqliteDict(str(path), autocommit=True) as db:  # Stores pickled values, as reports did before 2026-12-24.
        for key, item in value.items():
            db[key] = item
    assert load_saved_results(path) == value


@pytest.mark.parametrize('version', [2, -1, '1', 1.5, True, None])
def test_future_or_malformed_results_version_rejected(version, tmp_path):
    files = save(tmp_path, 'json', synthetic_provider())
    files.files.results.write_text('scoutsuite_results =\n' + json.dumps({'report_schema_version': version, 'services': {}}),
                                   encoding='utf-8')
    with pytest.raises(SchemaError, match='another version'):
        files.load_from_file('RESULTS')


@FORMATS
def test_exceptions_and_errors_are_not_versioned(tmp_path, result_format, extension):
    exceptions, errors = {'ec2': {'saved-finding': []}}, [{'message': 'synthetic'}]
    files = save(tmp_path, result_format, synthetic_provider(), exceptions, errors)
    assert files.load_from_file('EXCEPTIONS') == exceptions
    assert json.loads(files.files.errors.read_text(encoding='utf-8')) == errors
