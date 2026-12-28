"""SQS queues as their collector delivers them, from answers that a test describes by hand."""
import json

import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

STATEMENT = {'Effect': 'Allow', 'Principal': '*', 'Action': 'sqs:SendMessage', 'Resource': '*'}
UNKNOWN = dict.fromkeys(('kms_master_key_id', 'sqs_managed_sse_enabled', 'CreatedTimestamp', 'Policy'))


def url(name, account=ACCOUNT):
    return f'https://sqs.{REGION}.amazonaws.com/{account}/{name}'


def arn(name):
    return f'arn:aws:sqs:{REGION}:{ACCOUNT}:{name}'


def only_arn(request):
    return {'Attributes': {'QueueArn': arn(request['QueueUrl'].split('/')[-1])}}


def collect_queues(*urls, **answers):
    """({ID: queue}, gaps, account)"""
    every = {'ListQueues': {'QueueUrls': list(urls)}, 'GetQueueAttributes': only_arn, **answers}
    service, gaps, account = collect('sqs', {'sqs:' + name: answer for name, answer in every.items()})
    return service['regions'][REGION]['queues'], gaps, account


def test_attributes_of_a_queue():
    asked = []

    def answer(request):
        asked.append(sorted(request['AttributeNames']))
        return {'Attributes': {'QueueArn': arn('jobs'), 'CreatedTimestamp': '1750000000', 'KmsMasterKeyId': 'alias/k',
                               'SqsManagedSseEnabled': 'false', 'Policy': json.dumps({'Statement': STATEMENT})}}
    found, gaps, account = collect_queues(url('jobs'), GetQueueAttributes=answer)
    assert found == {get_non_provider_id('jobs'): {
        'arn': arn('jobs'), 'name': 'jobs', 'QueueUrl': url('jobs'), 'kms_master_key_id': 'alias/k',
        'sqs_managed_sse_enabled': 'false', 'CreatedTimestamp': '1750000000', 'Policy': {'Statement': [STATEMENT]}}}
    assert asked == [['CreatedTimestamp', 'KmsMasterKeyId', 'Policy', 'QueueArn', 'SqsManagedSseEnabled']]
    assert gaps == [] and account.messages == 0


def test_a_queue_without_a_policy_has_an_empty_one():
    found, gaps, _ = collect_queues(url('jobs'))
    assert found == {get_non_provider_id('jobs'): {
        **UNKNOWN, 'arn': arn('jobs'), 'name': 'jobs', 'QueueUrl': url('jobs'), 'Policy': {'Statement': []}}} and gaps == []


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('QueueUrls', ('NextToken', 'NextToken'), [url('one')], [url('two')])
    found, gaps, _ = collect_queues(ListQueues=pages)
    assert [queue['name'] for queue in found.values()] == ['one', 'two'] and gaps == []
    for problem, reason in ((denied(), 'AccessDenied'), (error('Throttling'), 'Throttled')):
        found, gaps, _ = collect_queues(ListQueues=broken_later(pages, 'NextToken', problem))
        assert [queue['name'] for queue in found.values()] == ['one'] and gaps == [('partial', 'sqs', reason, None)]
    assert collect_queues(ListQueues={})[:2] == ({}, [])  # AWS leaves an empty list out.


@pytest.mark.parametrize('answer, reason', [
    (denied(), 'QueueAttributes'), (error('Throttling'), 'QueueAttributes'), ({}, 'MalformedAttributes'),
    ({'Attributes': {'Policy': '{}'}}, 'MalformedAttributes')], ids=['refused', 'throttled', 'empty', 'no-arn'])
def test_a_refused_detail_costs_only_itself(answer, reason):
    """The URL names the account and the queue, if it has the usual form."""
    def attributes(request):
        if request['QueueUrl'] == url('one'):
            return only_arn(request)
        if isinstance(answer, Exception):
            raise answer
        return answer
    odd = 'https://queue.example.com/two'
    found, gaps, account = collect_queues(url('three'), odd, url('one'), GetQueueAttributes=attributes)
    unknown = {**UNKNOWN, 'details_collection_status': 'failed'}
    one = found.pop(get_non_provider_id('one'))
    assert one['arn'] == arn('one') and 'details_collection_status' not in one
    assert found == {get_non_provider_id('three'): {**unknown, 'arn': arn('three'), 'name': 'three', 'QueueUrl': url('three')},
                     get_non_provider_id('two'): {**unknown, 'arn': None, 'name': 'two', 'QueueUrl': odd}}
    assert set(gaps) == {('partial', 'sqs', reason, None)} and account.messages == 2


def test_a_deleted_queue_is_left_out():
    found, gaps, account = collect_queues(url('one'), GetQueueAttributes=error('AWS.SimpleQueueService.NonExistentQueue'))
    assert found == {} and gaps == [('partial', 'sqs', 'QueueDeleted', None)] and account.messages == 0


def test_a_refused_list_is_a_gap():
    found, gaps, account = collect_queues(ListQueues=denied())
    assert found == {} and gaps == [('denied', 'sqs', 'AccessDenied', None)] and account.messages == 1
