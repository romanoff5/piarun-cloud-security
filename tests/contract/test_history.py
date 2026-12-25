"""Saved reports keep their meaning: both formats, both schemas, with exceptions, evaluated again without a provider."""
import json
import sqlite3
from pathlib import Path

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases
from tests.contract.aws_account import SyntheticAccount
from tests.contract.canonical import load
from tests.contract.comparison import compare
from tests.contract.schema import schema_problems
from tests.contract.verdicts import verdict


SCHEMA_0 = Path(__file__).resolve().parents[1] / 'data/report-golden/aws-v0-results.js'
RULE, INSTANCE = 'rds-instance-publicly-accessible', 'db-public'
NEW_IN_SCHEMA_1 = ('report_schema_version', 'collection_status', 'services_from_earlier_run', 'item_keys')


@pytest.fixture(scope='module')
def saved(tmp_path_factory):
    folder = tmp_path_factory.mktemp('saved')
    return scanner.scan_aws(SyntheticAccount(databases.bad()), databases.SERVICES, folder)


def write(folder, results, result_format='json'):
    """Put results into a report folder, as an earlier scan would have left them."""
    target = folder / 'scoutsuite-results'
    target.mkdir()
    if result_format == 'sqlite':
        scanner.write_sqlite(target / 'scoutsuite_results_synthetic.db', results)
    else:
        text = 'scoutsuite_results =\n' + json.dumps(results)
        (target / 'scoutsuite_results_synthetic.js').write_text(text, encoding='utf-8')


def as_schema_0(results):
    """The same report without anything that schema 1 added."""
    if isinstance(results, dict):
        return {key: as_schema_0(value) for key, value in results.items() if key not in NEW_IN_SCHEMA_1}
    return [as_schema_0(value) for value in results] if isinstance(results, list) else results


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
@pytest.mark.parametrize('age', ['schema 1', 'schema 0'])
def test_a_report_evaluated_again_says_the_same(saved, tmp_path, result_format, age):
    before = saved.results()
    write(tmp_path, before if age == 'schema 1' else as_schema_0(before), result_format)
    after = scanner.replay(tmp_path, result_format=result_format).results()
    assert schema_problems(after) == []
    # Nobody recorded what is missing in an old report, so it cannot be clean.
    gap = ('gap', 'assessment', 'all', 'partial', 'EarlierReportWithoutStatus')
    assert [difference.record for difference in compare(before, after)] == ([] if age == 'schema 1' else [gap])


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
def test_a_minimal_old_report_stays_readable(tmp_path, result_format):
    write(tmp_path, load(SCHEMA_0), result_format)
    path = next((tmp_path / 'scoutsuite-results').iterdir())
    results = scanner.read_results(path, result_format)
    assert results == load(SCHEMA_0)
    assert [row['rule_id'] for row in scanner.export_rows(results)] == ['iam-root-account-no-mfa']


def test_an_exception_hides_its_item_only(saved, tmp_path):
    results = saved.results()
    item = results['services']['rds']['findings'][RULE]['items'][0]
    exceptions = tmp_path / 'exceptions.js'
    exceptions.write_text('exceptions =\n' + json.dumps({'rds': {RULE: [item]}}), encoding='utf-8')
    write(tmp_path, results)
    after = scanner.replay(tmp_path, exceptions=str(exceptions)).results()
    assert verdict(after, RULE).status != 'flagged'
    assert {difference.record[2] for difference in compare(results, after)} == {RULE}


def test_the_database_has_one_row_for_each_part(saved, tmp_path):
    write(tmp_path, saved.results(), 'sqlite')
    with sqlite3.connect(next((tmp_path / 'scoutsuite-results').glob('*.db'))) as database:
        keys = {key for key, in database.execute('select key from unnamed')}
    database.close()
    assert {'services', 'last_run', 'report_schema_version'} <= keys
