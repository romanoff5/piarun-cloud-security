"""What the AWS base of piarun makes of the answers of AWS: lists, gaps, messages and counts."""
import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import boto3
from botocore.exceptions import ClientError, ConnectTimeoutError, EndpointConnectionError, ReadTimeoutError
from botocore.stub import Stubber
import pytest

from piarun.providers import aws
from piarun.providers.run_context import get_current_run_context
from tests.contract.aws_errors import denied, error as client_error
from tests.contract.test_aws_base import in_run

read_lists = aws.AWSFacadeUtils.get_multiple_entities_from_all_pages


def queues(*answers):
    """Read the queues with a real client that gets these answers. Returns the lists, gaps and counted answers."""
    client = boto3.Session('synthetic', 'synthetic', region_name='eu-west-1').client('sqs')
    stubber = Stubber(client)
    for answer in answers:
        if isinstance(answer, str):
            stubber.add_client_error('list_queues', answer, http_status_code=403)
        else:
            stubber.add_response('list_queues', answer)

    async def action():
        with stubber:
            lists = await read_lists(
                'sqs', 'eu-west-1', SimpleNamespace(client=lambda *_, **__: client), 'list_queues', ['QueueUrls'])
        return lists, get_current_run_context().aws_telemetry_snapshot()['api']['sqs', 'eu-west-1']['operations']['ListQueues']

    (lists, counts), gaps = in_run(action, 'sqs')
    return lists, gaps, {outcome: number for outcome, number in counts.items() if number}


def test_pages_of_the_sdk_are_read_and_counted():
    lists, gaps, counts = queues({'QueueUrls': ['a'], 'NextToken': 'more'}, {'QueueUrls': ['b']})
    assert lists == {'QueueUrls': ['a', 'b']} and gaps == [] and counts == {'success': 2}


def test_a_refused_second_page_keeps_the_first():
    lists, gaps, counts = queues({'QueueUrls': ['a'], 'NextToken': 'more'}, 'AccessDeniedException')
    assert lists == {'QueueUrls': ['a']} and isinstance(lists['QueueUrls'], aws.IncompleteList)
    assert gaps == [('denied', 'sqs', 'AccessDenied', 'eu-west-1')] and counts == {'success': 1, 'denied': 1}


def read_with(session):
    """Let elbv2 read two lists of ec2. Returns the lists, gaps and messages."""
    async def action():
        lists = await read_lists('ec2', 'r', session, 'describe_things', ['A', 'B'])
        return lists, get_current_run_context().errors

    (lists, errors), gaps = in_run(action, 'elbv2')
    return lists, gaps, errors


@pytest.mark.parametrize('problem, reason, kind', [
    (denied(), 'AccessDenied', 'AccessDenied'), (client_error('InvalidAction'), 'UnsupportedOperation', 'InvalidAction'),
    (ConnectTimeoutError(endpoint_url='x'), 'Timeout', 'ConnectTimeoutError'),
    (EndpointConnectionError(endpoint_url='x'), 'Timeout', 'EndpointConnectionError'),
    ([{'A': [], 'B': None}], 'MalformedPage', 'MalformedPage')])
def test_an_unread_list_leaves_a_message_of_the_service_that_needs_it(problem, reason, kind):
    session = Mock()
    session.client.return_value.get_paginator.return_value.paginate.side_effect = [problem]
    lists, gaps, (message,) = read_with(session)
    assert lists == {'A': [], 'B': []} and [gap[1:] for gap in gaps] == [('ec2', reason, 'r')]
    assert message['service'] == 'elbv2'
    assert message['exception'] == f'describe_things of ec2 in r was not read: {reason} ({kind})'


def paged(*answers):
    """A session whose client gives these pages. An error is raised when its page is asked for."""
    def paginate(**_):
        for answer in answers:
            if isinstance(answer, Exception):
                raise answer
            yield answer

    session = Mock()
    session.client.return_value.get_paginator.return_value.paginate = paginate
    return session


@pytest.mark.parametrize('second, reason', [
    (denied(), 'AccessDenied'), (client_error('UnsupportedOperation'), 'UnsupportedOperation'),
    (ReadTimeoutError(endpoint_url='x'), 'Timeout'), ({'A': [3], 'B': None}, 'MalformedPage'), ({'B': [3]}, 'MalformedPage'),
    ('no page', 'MalformedPage')])
def test_the_pages_before_a_failure_stay_and_a_bad_page_adds_nothing(second, reason):
    first = {'A': [1], 'B': [2]}
    lists, gaps, messages = read_with(paged(first, second, {'A': [4], 'B': [4]}))
    assert lists == first and all(isinstance(found, aws.IncompleteList) for found in lists.values())
    assert [gap[1:] for gap in gaps] == [('ec2', reason, 'r')] and len(messages) == 1
    assert first == {'A': [1], 'B': [2]}, 'the answer of the SDK is not changed'

    lists, gaps, messages = read_with(paged(second, first))
    assert lists == {'A': [], 'B': []} and all(isinstance(found, aws.IncompleteList) for found in lists.values())
    assert [gap[1:] for gap in gaps] == [('ec2', reason, 'r')] and len(messages) == 1


def test_any_failure_after_the_first_page_keeps_the_pages_before_it():
    """X-54: a page that AWS throttles costs only itself. The gap names the operation, as a caller would."""
    lists, gaps, messages = read_with(paged({'A': [1], 'B': [2]}, client_error('ThrottlingException'), {'A': [3], 'B': [4]}))
    assert lists == {'A': [1], 'B': [2]} and all(isinstance(found, aws.IncompleteList) for found in lists.values())
    assert gaps == [('failed', 'ec2', 'DescribeThingsThrottlingException', 'r')] and len(messages) == 1


def test_a_failure_of_the_first_page_that_is_for_the_caller_is_raised():
    with pytest.raises(ClientError, match='ThrottlingException'):
        read_with(paged(client_error('ThrottlingException'), {'A': [1], 'B': [2]}))


def test_a_cancelled_call_gives_no_list():
    asked, go_on = threading.Event(), threading.Event()

    def paginate(**_):
        yield {'A': [1], 'B': [2]}
        asked.set()
        go_on.wait(5)
        raise denied()

    session = Mock()
    session.client.return_value.get_paginator.return_value.paginate = paginate

    async def action():
        reading = asyncio.ensure_future(read_lists('ec2', 'r', session, 'describe_things', ['A', 'B']))
        await asyncio.to_thread(asked.wait, 5)
        reading.cancel()
        try:
            with pytest.raises(asyncio.CancelledError):
                await reading
        finally:
            go_on.set()
        return get_current_run_context().errors

    assert in_run(action) == ([], [])


def test_without_a_client_every_list_is_incomplete_and_there_is_one_message():
    lists, gaps, (message,) = read_with(Mock(client=Mock(side_effect=ValueError('synthetic'))))
    assert lists == {'A': [], 'B': []} and all(isinstance(found, aws.IncompleteList) for found in lists.values())
    assert gaps == [('failed', 'ec2', 'ClientConstruction', region) for region in (None, 'r')]
    assert message['service'] == 'elbv2' and 'synthetic' in message['exception']


def counted(service, **answer):
    """The outcomes that are counted for one answer."""
    session = Mock()

    async def action():
        aws.AWSFacadeUtils.get_client(service, session)
        session.client.return_value.meta.events.register.call_args.args[1](**answer)
        return get_current_run_context().aws_telemetry_snapshot()['api']

    counts, gaps = in_run(action)
    assert gaps == []
    return {outcome for record in counts.values() for outcome, number in record.items() if number == 1}


@pytest.mark.parametrize('service, operation, status, code, outcome', [
    ('s3', 'GetPublicAccessBlock', 404, 'NoSuchPublicAccessBlockConfiguration', 'absent'),
    ('s3', 'GetBucketEncryption', 404, 'ServerSideEncryptionConfigurationNotFoundError', 'absent'),
    ('backup', 'GetBackupVaultAccessPolicy', 403, 'ResourceNotFoundException', 'absent'),
    ('backup', 'ListBackupPlans', 404, 'ResourceNotFoundException', 'failed'),
    ('ec2', 'DescribeVpcs', 403, 'ExpiredToken', 'denied'), ('ec2', 'DescribeVpcs', 401, 'AuthFailure', 'denied'),
    ('s3', 'HeadBucket', 403, None, 'denied'), ('s3', 'HeadBucket', 404, None, 'failed'),
    ('s3', 'ListBuckets', 200, 'InternalError', 'failed'), ('s3', 'ListBuckets', 200, 'AccessDenied', 'denied'),
    ('s3', 'ListBuckets', 200, None, 'success')])
def test_the_outcome_of_an_answer(service, operation, status, code, outcome):
    parsed = {'Error': {'Code': code}} if code else {}
    answer = {'http_response': Mock(status_code=status), 'parsed': parsed, 'event_name': f'after-call.{service}.{operation}'}
    assert counted(service, **answer) == {outcome}


@pytest.mark.parametrize('answer', [
    {}, {'http_response': None, 'parsed': {}, 'event_name': 'after-call.s3.ListBuckets'},
    {'http_response': Mock(status_code=200), 'parsed': None, 'event_name': 'after-call.s3.ListBuckets'},
    {'http_response': Mock(status_code='200'), 'parsed': {}, 'event_name': 'after-call.s3.ListBuckets'}])
def test_an_answer_that_is_not_understood_is_not_counted_and_does_no_harm(answer):
    assert counted('s3', **answer) == set()
