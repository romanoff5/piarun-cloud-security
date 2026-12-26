"""What AWS modules expect of their base, .scratch/pci-05/base-requirement.md. Every implementation in BASES has to do the same."""
import asyncio
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock

from botocore.exceptions import ReadTimeoutError
import pytest

from ScoutSuite.core.run_context import RunContext, current_service
from ScoutSuite.providers import utils
from ScoutSuite.providers.aws.facade.basefacade import AWSBaseFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList
from ScoutSuite.providers.aws.resources.base import AWSCompositeResources, AWSResources
from ScoutSuite.providers.aws.resources.regions import Regions
from tests.contract.aws_errors import denied, error as client_error

INHERITED = SimpleNamespace(
    get_non_provider_id=utils.get_non_provider_id, run_concurrently=utils.run_concurrently, map_concurrently=utils.map_concurrently,
    get_and_set_concurrently=utils.get_and_set_concurrently, AWSBaseFacade=AWSBaseFacade, AWSFacadeUtils=AWSFacadeUtils,
    IncompleteList=IncompleteList, AWSResources=AWSResources, AWSCompositeResources=AWSCompositeResources, Regions=Regions)
BASES = {'inherited': INHERITED}
WORKERS = 3


@pytest.fixture(params=BASES.values(), ids=list(BASES))
def base(request):
    return request.param


def in_run(action, service='ec2'):
    """The result of an async action, and the gaps as (status, scope, reason, Region)."""
    context = RunContext('aws', max_workers=WORKERS).setup()
    token = current_service.set(service)
    try:
        result = context.loop.run_until_complete(action())
        return result, [(gap['status'], gap['scope'], gap['reason_code'], gap.get('region')) for gap in context.collection_issues]
    finally:
        current_service.reset(token)
        context.cleanup()


def test_the_id_of_a_name_never_changes(base):
    assert base.get_non_provider_id('a.b/ü') == 'scoutid-2f472e0c9d9aafdb0e51526a53c2c55d481465f5'


def test_requests_run_in_threads_and_never_more_than_allowed(base):
    lock, running, most, threads = threading.Lock(), [0], [0], set()

    def request():
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
            threads.add(threading.get_ident())
        time.sleep(0.02)
        with lock:
            running[0] -= 1
        return current_service.get()

    async def action():
        return await asyncio.gather(*(base.run_concurrently(request) for _ in range(12)))

    results, _ = in_run(action)
    assert results == ['ec2'] * 12 and most[0] == WORKERS and threading.get_ident() not in threads


def test_a_failed_request_is_sent_once_and_raises_its_own_error(base):
    request = Mock(side_effect=client_error('ThrottlingException'))
    with pytest.raises(type(request.side_effect)):
        in_run(lambda: base.run_concurrently(request))
    assert request.call_count == 1


def test_results_keep_the_order_of_the_items_and_a_failure_is_a_gap(base):
    async def double(item, *, plus):
        await asyncio.sleep(0.01 * (5 - item))
        if item == 2:
            raise ValueError('synthetic')
        return 2 * item + plus

    results, gaps = in_run(lambda: base.map_concurrently(double, [1, 2, 3, 4], plus=1))
    assert results == [3, 7, 9] and gaps == [('failed', 'assessment', 'ChildTaskError', None)]
    assert in_run(lambda: base.map_concurrently(double, [], plus=1)) == ([], [])


def test_every_function_sees_every_item(base):
    async def first(item, region):
        item['first'] = region

    async def second(item, region):
        if item['id'] == 1:
            raise ValueError('synthetic')
        item['second'] = region

    items = [{'id': 1}, {'id': 2}]
    _, gaps = in_run(lambda: base.get_and_set_concurrently([first, second], items, region='r'))
    assert items == [{'id': 1, 'first': 'r'}, {'id': 2, 'first': 'r', 'second': 'r'}]
    assert gaps == [('failed', 'assessment', 'ChildTaskError', None)]


def test_cancelling_stops_the_other_items(base):
    ended = []

    async def endless(item):
        try:
            await asyncio.sleep(30)
        finally:
            ended.append(item)

    async def action():
        task = asyncio.ensure_future(base.map_concurrently(endless, [1, 2, 3, 4, 5]))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    _, gaps = in_run(action)
    assert sorted(ended) == [1, 2, 3] and gaps == []


def pages_of(base, monkeypatch, *answers):
    """get_all_pages for a client whose pages are these answers. An error is raised when its page is asked for."""
    def paginate(**_):
        for answer in answers:
            if isinstance(answer, Exception):
                raise answer
            yield answer

    client = Mock()
    client.get_paginator.return_value.paginate = paginate
    monkeypatch.setattr(base.AWSFacadeUtils, 'get_client', staticmethod(lambda *_: client))
    return in_run(lambda: base.AWSFacadeUtils.get_all_pages('ec2', 'eu-west-1', None, 'describe_things', 'Things', Filters=[]))


def test_all_pages_are_one_list(base, monkeypatch):
    found, gaps = pages_of(base, monkeypatch, {'Things': [1, 2]}, {'Things': []}, {'Things': [3]})
    assert found == [1, 2, 3] and not isinstance(found, base.IncompleteList) and gaps == []


@pytest.mark.parametrize('error, status, reason', [
    (denied(), 'denied', 'AccessDenied'), (client_error('UnsupportedOperation'), 'unsupported', 'UnsupportedOperation'),
    (ReadTimeoutError(endpoint_url='x'), 'failed', 'Timeout'), ({'Other': []}, 'failed', 'MalformedPage')])
def test_an_unread_list_is_incomplete_and_a_gap(base, monkeypatch, error, status, reason):
    found, gaps = pages_of(base, monkeypatch, error)
    assert isinstance(found, base.IncompleteList) and found == [] and gaps == [(status, 'ec2', reason, 'eu-west-1')]


def test_other_errors_are_for_the_caller(base, monkeypatch):
    with pytest.raises(Exception, match='InvalidParameterValue'):
        pages_of(base, monkeypatch, client_error('InvalidParameterValue'))
