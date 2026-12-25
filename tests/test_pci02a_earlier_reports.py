"""PCI-02A: a report that is updated (D-04) or evaluated again says what it does not know."""
import json

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied
from tests.contract.other_accounts import azure_storage_account
from tests.contract.schema import schema_problems


QUEUE = 'https://sqs.eu-west-1.amazonaws.com/111111111111/one'
ANSWERS = {'sqs:ListQueues': {'QueueUrls': [QUEUE]}, 'sqs:GetQueueAttributes': {'Attributes': {
    'QueueArn': 'arn:aws:sqs:eu-west-1:111111111111:one', 'CreatedTimestamp': '1700000000',
    'LastModifiedTimestamp': '1700000000'}}}


def summary(results, service):
    return results['last_run']['summary'][service]


def reasons(results, service):
    return {issue['status'] for issue in results['collection_status']['issues'] if issue['scope'] == service}


def rows(results, service):
    return [row for row in results['collection_status']['coverage_matrix']['rows'] if row['service'] == service]


def rewrite(run, change):
    """Change the saved results, as if an older version had written them."""
    results = run.results()
    change(results)
    run.results_file().write_text('scoutsuite_results =\n' + json.dumps(results), encoding='utf-8')


def assert_taken_over(first, second, service):
    assert rows(second, service) == rows(first, service) != []
    assert summary(second, service) == summary(first, service)
    assert second['services'][service] == first['services'][service]
    assert second['services_from_earlier_run'][service] == first['last_run']['time']


def test_aws_gaps_survive_an_update(tmp_path):
    refused = {**ANSWERS, 'sns:ListTopics': denied()}
    first = scanner.scan_aws(SyntheticAccount(refused), ['sns', 'sqs'], tmp_path).results()
    assert summary(first, 'sns')['status'] == 'incomplete' and reasons(first, 'sns') == {'denied'}
    account = SyntheticAccount(ANSWERS)
    second = scanner.scan_aws(account, ['ses'], tmp_path, update=True).results()
    assert not any(request.startswith(('sns:', 'sqs:')) for request in account.requests)
    assert summary(second, 'sns')['status'] == 'incomplete' and reasons(second, 'sns') == {'denied'}
    assert_taken_over(first, second, 'sns')
    assert_taken_over(first, second, 'sqs')
    assert schema_problems(second) == []


def test_the_time_of_collection_survives_two_updates(tmp_path):
    first = scanner.scan_aws(SyntheticAccount(ANSWERS), ['sqs'], tmp_path)
    rewrite(first, lambda results: results['last_run'].update(time='2026-01-01 00:00:00+0000'))
    scanner.scan_aws(SyntheticAccount({}), ['sns'], tmp_path, update=True)
    third = scanner.scan_aws(SyntheticAccount({}), ['ses'], tmp_path, update=True).results()
    assert third['services_from_earlier_run']['sqs'] == '2026-01-01 00:00:00+0000'
    assert third['services_from_earlier_run']['sns'] > '2026-01-02'


def test_a_service_that_is_collected_again_loses_its_gap(tmp_path):
    scanner.scan_aws(SyntheticAccount({'sns:ListTopics': denied()}), ['sns'], tmp_path)
    second = scanner.scan_aws(SyntheticAccount({}), ['sns'], tmp_path, update=True).results()
    assert reasons(second, 'sns') == set() and second['services_from_earlier_run'] == {}


@pytest.mark.parametrize('change', [
    lambda results: results.pop('collection_status'), lambda results: results['collection_status'].pop('issues')])
def test_an_older_report_without_status_is_unknown(tmp_path, change):
    first = scanner.scan_azure_storage([], tmp_path)
    assert summary(first.results(), 'storageaccounts')['status'] == 'not_in_use'
    rewrite(first, change)
    second = scanner.scan_azure_storage([], tmp_path, services=['rbac'], update=True).results()
    assert summary(second, 'storageaccounts')['status'] == 'incomplete'
    assert {'status': 'partial', 'scope': 'storageaccounts', 'reason_code': 'EarlierReportWithoutStatus'} \
        in second['collection_status']['issues']
    assert second['collection_status']['complete'] is False


def test_azure_gaps_survive_an_update(tmp_path):  # Also D-10: the collector logs the error and returns an empty list.
    def refused():
        raise PermissionError('synthetic')

    first = scanner.scan_azure_storage(refused, tmp_path).results()
    assert summary(first, 'storageaccounts')['status'] == 'incomplete'
    second = scanner.scan_azure_storage([], tmp_path, services=['rbac'], update=True).results()
    assert summary(second, 'storageaccounts')['status'] == 'incomplete'
    assert reasons(second, 'storageaccounts') == reasons(first, 'storageaccounts') != set()


def test_a_replay_that_is_not_supported_fails_and_changes_nothing(tmp_path):
    """D-07 cannot happen: --local ends for every provider but AWS before a partition is saved."""
    before = scanner.scan_azure_storage([azure_storage_account('one')], tmp_path).results()
    run = scanner.replay(tmp_path, 'azure')
    assert run.exit_code == 102 and run.results() == before


def test_a_replayed_aws_report_keeps_its_partition(tmp_path):
    first = scanner.scan_aws(SyntheticAccount(ANSWERS), ['sqs'], tmp_path)
    rewrite(first, lambda results: results.update(partition='aws-cn'))
    assert scanner.replay(tmp_path).results()['partition'] == 'aws-cn'
