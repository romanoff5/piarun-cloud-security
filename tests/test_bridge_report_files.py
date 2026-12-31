"""Between the scanner and the files of a report: which fields go in, that no secret does, and what an SDK object leaves."""
import ast
import json
import re
from types import SimpleNamespace

import pytest

from piarun.contracts import SchemaError
from ScoutSuite.bridge.collected import as_data
from ScoutSuite.bridge.report_files import NOT_REPORTED, REPORTED, ReportFiles, fields_of
from ScoutSuite.core.findings_report import load_results
from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.mapping import report
from tests.contract.other_accounts import azure_storage_account, gcp_bucket
from tests.fixtures import ROOT


PROVIDERS = ROOT / 'ScoutSuite/providers'
SECRET = 'SYNTHETIC-SECRET'
TIME = re.compile(rb'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d')
SCANS = {
    'aws': lambda folder: scanner.scan_aws(SyntheticAccount({}), ['sqs'], folder, aws_secret_access_key=SECRET,
                                           aws_session_token=SECRET),
    'azure': lambda folder: scanner.scan_azure_storage([azure_storage_account('plain')], folder, client_secret=SECRET),
    'gcp': lambda folder: scanner.scan_gcp_storage([gcp_bucket('plain')], folder)}


def _own_fields(path):
    """Names that the code of a provider assigns to itself, without internal ones."""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    return {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)
            and isinstance(node.value, ast.Name) and node.value.id == 'self' and not node.attr.startswith('_')}


@pytest.mark.parametrize('path', sorted(PROVIDERS.glob('*/provider.py')), ids=lambda path: path.parent.name)
def test_every_field_of_a_provider_is_named(path):
    """A new field has to be put into REPORTED or NOT_REPORTED, so that nobody loses it or publishes a secret unnoticed."""
    assert _own_fields(path) - REPORTED - NOT_REPORTED == set()
    assert len(_own_fields(path)) > 3 and not REPORTED & NOT_REPORTED


@pytest.mark.parametrize('provider', SCANS)
def test_a_scan_writes_the_named_fields_and_no_secret(provider, tmp_path):
    results = SCANS[provider](tmp_path).results()
    assert set(results) <= REPORTED and {'services', 'collection_status', 'report_schema_version'} <= set(results)
    data = [path.read_bytes() for path in (tmp_path / 'scoutsuite-results').iterdir()]
    assert len(data) == 2 and not any(SECRET.encode() in content for content in data)


def test_no_secret_from_a_provider_or_a_saved_report():
    secret = {**dict.fromkeys(NOT_REPORTED, SECRET), '_facade': SECRET, 'account_id': '1'}
    assert fields_of(SimpleNamespace(**secret)) == fields_of(secret) == {'account_id': '1'}


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
@pytest.mark.parametrize('debug, indent', [(False, None), (True, 4)])
def test_the_form_of_the_files_stays(tmp_path, result_format, debug, indent):
    """The bytes that reports had before piarun wrote them. Other programs read these files too."""
    exceptions, errors = {'s3': {'b': [], 'a': ['s3.ä']}}, [{'service': 's3', 'exception': 'ä'}]
    payload = {**report(), 'credentials': SECRET, 'odd': {'z', 'a'}}
    ReportFiles(tmp_path, 'demo', result_format).save(payload, exceptions, errors, lambda _: True, debug)
    found = {path.name: path.read_bytes() for path in (tmp_path / 'scoutsuite-results').iterdir()}

    def text(content, indent):
        return json.dumps(content, sort_keys=True, separators=(',', ': '), indent=indent).encode('ascii') + b'\n'

    results = {**report(), 'odd': ['a', 'z']}
    assert found.pop('scoutsuite_exceptions_demo.js') == b'exceptions =\n' + text(exceptions, indent)
    assert found.pop('scoutsuite_errors_demo.json') == text(errors, 4)
    if result_format == 'json':
        assert found == {'scoutsuite_results_demo.js': b'scoutsuite_results =\n' + text(results, indent)}
    else:
        assert set(found) == {'scoutsuite_results_demo.db'}
        assert load_results(tmp_path / 'scoutsuite-results/scoutsuite_results_demo.db') == results


def test_an_unknown_field_of_a_saved_report_stays(tmp_path):
    run = scanner.scan_aws(SyntheticAccount({}), ['sqs'], tmp_path)
    results = {**run.results(), 'added_by_a_later_version': {'a': [1]}}
    run.results_file().write_text('scoutsuite_results =\n' + json.dumps(results), encoding='utf-8')
    assert scanner.replay(tmp_path).results()['added_by_a_later_version'] == {'a': [1]}


class Hidden:
    """An object of an SDK that shows no fields."""


def test_an_object_that_shows_nothing_is_a_gap_of_its_service():
    services = {'vm': {'one': [Hidden()], 'two': Hidden()}, 'disk': {'name': 'a'}, 'net': {'x': SimpleNamespace(a=1)}}
    with scanner.run_context('azure') as context:
        assert as_data(services) == {'vm': {'one': [{}], 'two': {}}, 'disk': {'name': 'a'}, 'net': {'x': {'a': 1}}}
        assert [(issue['scope'], issue['status'], issue['reason_code']) for issue in context.collection_issues] == [
            ('vm', 'partial', 'UnreadableValue')]
    with pytest.raises(SchemaError, match='shows no fields'):
        as_data(services)


def test_such_an_object_makes_the_scan_incomplete(tmp_path):
    plain, odd = azure_storage_account('plain'), azure_storage_account('odd')
    odd.encryption.key_source = Hidden()  # The collector passes this field on as it is.
    assert scanner.scan_azure_storage([plain], tmp_path / 'one').results()['collection_status']['complete'] is True
    status = scanner.scan_azure_storage([odd], tmp_path / 'two').results()['collection_status']
    assert status['complete'] is False and status['status'] == 'partial'
    assert [(issue['scope'], issue['reason_code']) for issue in status['issues']] == [('storageaccounts', 'UnreadableValue')]


@pytest.mark.parametrize('content, problem', [
    ('{"provider_code": "aws", "services": {}}', None), ('scoutsuite_results =\n{"provider_code": "aws", "services": {}}', None),
    ('exceptions =\n{}', 'first line'), ('{"report_schema_version": 2}', 'another version'), ('{"services": []}', 'Not a results')])
def test_the_file_that_a_user_names(tmp_path, content, problem):
    path = tmp_path / 'saved.json'
    path.write_text(content, encoding='utf-8')
    if problem is None:
        assert load_results(path)['services'] == {}
        return
    with pytest.raises(ValueError, match=problem):
        load_results(path)
