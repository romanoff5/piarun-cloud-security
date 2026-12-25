"""PCI-02A: a saved report that is evaluated again keeps its gaps (D-14), in both formats and on every system (D-15)."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, messaging
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied
from tests.contract.canonical import findings_of, status_of
from tests.contract.comparison import compare


def statuses(results, wanted):
    return {status_of(finding) for service, _, finding in findings_of(results) if service == wanted}


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
def test_a_refused_list_stays_a_gap(tmp_path, result_format):
    account = SyntheticAccount({**messaging.good(), 'sns:ListTopics': denied()})
    before = scanner.scan_aws(account, messaging.SERVICES, tmp_path, result_format=result_format).results()
    assert statuses(before, 'sns') == {'incomplete'}
    for _ in range(2):  # The second time reads what the first one wrote.
        run = scanner.replay(tmp_path, result_format=result_format)
        assert run.exit_code == 0
        assert compare(before, run.results()) == []
    summary = run.results()['last_run']['summary']
    assert (summary['sns']['status'], summary['sqs']['status']) == ('incomplete', 'passed')


def test_missing_evidence_of_one_rule_stays_with_its_service(tmp_path):
    instances = databases.good()['rds:DescribeDBInstances']['DBInstances']
    without = [{key: value for key, value in row.items() if key != 'StorageEncrypted'} for row in instances]
    account = SyntheticAccount({**databases.good(), 'rds:DescribeDBInstances': {'DBInstances': without}})
    before = scanner.scan_aws(account, databases.SERVICES, tmp_path).results()
    after = scanner.replay(tmp_path).results()
    assert statuses(before, 'rds') == statuses(after, 'rds') == {'incomplete', 'flagged'}
    assert before['collection_status']['coverage_matrix'] == after['collection_status']['coverage_matrix']


def test_the_database_can_be_replaced_after_reading(tmp_path):
    scanner.write_sqlite(tmp_path / 'one.db', {'services': {}})
    assert scanner.read_results(tmp_path / 'one.db', 'sqlite') == {'services': {}}
    (tmp_path / 'one.db').replace(tmp_path / 'two.db')
