"""Generated reports follow the described results schema, and the description notices damage."""
import copy
import json

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount, days_ago
from tests.contract.other_accounts import azure_storage_account, gcp_bucket
from tests.contract.schema import schema_problems


def scan(provider, folder, **options):
    if provider == 'azure':
        return scanner.scan_azure_storage([azure_storage_account('plain', https_only=False)], folder, **options)
    if provider == 'gcp':
        return scanner.scan_gcp_storage([gcp_bucket('plain', versioning=False)], folder, **options)
    account = SyntheticAccount({'s3:ListBuckets': {'Buckets': [{'Name': 'plain', 'CreationDate': days_ago(9)}]},
                                's3:GetBucketLocation': {'LocationConstraint': 'eu-west-1'}})
    return scanner.scan_aws(account, ['s3'], folder, **options)


@pytest.mark.parametrize('provider', ['aws', 'azure', 'gcp'])
def test_both_formats_hold_the_same_valid_payload(provider, tmp_path):
    text = scan(provider, tmp_path / 'js').results()
    database = scan(provider, tmp_path / 'db', result_format='sqlite')
    assert database.results_file('db') and not database.results_file('js')
    binary = database.results()
    assert schema_problems(text) == schema_problems(binary) == []
    text['last_run'].pop('time'), binary['last_run'].pop('time')
    if provider == 'aws':  # The synthetic creation date moves with the clock.
        text, binary = (json.dumps(value, sort_keys=True) for value in (text['services']['s3'], binary['services']['s3']))
    assert text == binary


def test_files_of_a_report(tmp_path):
    scan('gcp', tmp_path)
    files = {path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob('*') if path.is_file()}
    assert {'synthetic.html', 'scoutsuite-results/scoutsuite_results_synthetic.js',
            'scoutsuite-results/scoutsuite_exceptions_synthetic.js'} <= files
    lines = {name: (tmp_path / f'scoutsuite-results/scoutsuite_{name}_synthetic.js').read_text(encoding='utf-8').split('\n')[0]
             for name in ('results', 'exceptions')}
    assert lines == {'results': 'scoutsuite_results =', 'exceptions': 'exceptions ='}


@pytest.fixture(scope='module')
def valid(tmp_path_factory):
    return scan('gcp', tmp_path_factory.mktemp('valid')).results()


def first_finding(results):
    return next(iter(results['services']['cloudstorage']['findings'].values()))


@pytest.mark.parametrize('damage, expected', [
    (lambda results: results.pop('last_run'), 'results.last_run'),
    (lambda results: results.update(report_schema_version=2), 'not 1'),
    (lambda results: results['collection_status'].update(complete='yes'), 'collection_status.complete'),
    (lambda results: results['collection_status']['issues'].append({'scope': 's3'}), 'issue 0.status'),
    (lambda results: first_finding(results).update(flagged_items=7), 'flagged_items is not the number'),
    (lambda results: first_finding(results).update(level='low'), 'level'),
    (lambda results: first_finding(results).update(items=['iam.users.x'], flagged_items=1), 'item path'),
])
def test_damage_is_noticed(valid, damage, expected):
    results = copy.deepcopy(valid)
    damage(results)
    assert any(expected in problem for problem in schema_problems(results))


def test_additional_fields_are_allowed(valid):
    results = copy.deepcopy(valid)
    results['new_field'] = first_finding(results)['another'] = True
    assert schema_problems(results) == []
