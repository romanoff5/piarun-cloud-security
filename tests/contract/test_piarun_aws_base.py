"""What the AWS base of piarun promises beyond the common contract: limits, cancellation, messages and children."""
import asyncio
from unittest.mock import Mock

import pytest

from piarun.providers import aws
from piarun.providers.run_context import get_current_run_context
from tests.contract.adapter_current import AWS_BASE
from tests.contract.aws_errors import denied, error as client_error
from tests.contract.test_aws_base import WORKERS, in_run


def test_the_bridge_hands_on_the_same_objects():
    assert sorted(AWS_BASE.__all__) == sorted(aws.__all__)
    assert all(getattr(AWS_BASE, name) is getattr(aws, name) for name in aws.__all__)
    assert len(aws.DENIED_CODES) == 5 and 'AccessDeniedFault' in aws.DENIED_CODES


def test_tasks_are_few_belong_to_the_run_and_leave_a_message_if_they_fail():
    alive = []

    async def work(item):
        alive.append(len(get_current_run_context()._children))
        await asyncio.sleep(0)
        if item == 7:
            raise client_error('customer-name')
        return item

    async def action():
        return await aws.map_concurrently(work, range(40)), get_current_run_context().errors

    (results, (message,)), gaps = in_run(action)
    assert results == [item for item in range(40) if item != 7] and max(alive) == WORKERS
    assert 'customer-name' in message['exception'] and gaps == [('failed', 'assessment', 'ChildTaskError', None)]


def test_a_run_that_ends_its_tasks_does_not_look_like_an_empty_result():
    async def work(_):
        get_current_run_context().cancel_all_tasks()
        await asyncio.sleep(0)

    with pytest.raises(asyncio.CancelledError):
        in_run(lambda: aws.map_concurrently(work, [1]))


def test_helpers_work_without_a_run():
    async def double(item):
        return await aws.run_concurrently(lambda: 2 * item)

    aws.AWSFacadeUtils.record_listing_failure('ec2', denied(), 'ListThings')
    aws.AWSFacadeUtils.record_incomplete('ec2', aws.IncompleteList(), 'ListThings')
    aws.report_failure('synthetic')
    assert asyncio.run(aws.map_concurrently(double, range(15))) == [2 * item for item in range(15)]


def test_a_message_has_the_place_of_the_error_if_there_is_one(caplog):
    async def action():
        aws.report_failure('nothing is handled')
        try:
            raise ValueError('synthetic')
        except ValueError:
            aws.report_failure('something is handled')
        return get_current_run_context().errors

    (plain, handled), gaps = in_run(action)
    assert plain == {**dict.fromkeys(handled), 'service': 'ec2', 'exception': 'nothing is handled', 'traceback': ''}
    assert handled['file'] == __file__ and handled['line'] > 0 and 'ValueError: synthetic' in handled['traceback']
    assert caplog.messages == ['nothing is handled', 'something is handled'] and gaps == []


def test_resources_of_a_region_know_it():
    class Topics(aws.RegionResources):
        async def fetch_all(self):
            self['topic'] = self.facade, self.region

    for topics in (Topics('facade', 'r'), Topics(region='r', facade='facade')):
        in_run(topics.fetch_all)
        assert topics == {'topic': ('facade', 'r')} and isinstance(topics, aws.AWSResources)
        assert (topics.facade, topics.region) == ('facade', 'r')


class Child(aws.AWSResources):
    """Finds one resource with its own name. Subclasses say how long it takes, how it ends, and where to note that it ended."""
    seconds, problem, ended = 0, None, []

    def __init__(self, facade, region=None):
        super().__init__(facade)

    async def fetch_all(self):
        self[type(self).__name__] = {}
        try:
            await asyncio.sleep(self.seconds)
        finally:
            await asyncio.sleep(0)
            self.ended.append(self)
        if self.problem:
            raise self.problem


def parent_of(*children):
    """A resource with these children, given as (name, attributes of the class)."""
    class Parent(aws.AWSCompositeResources):
        _children = [(type(f'Child{place}', (Child,), attributes), name) for place, (name, attributes) in enumerate(children)]
    return Parent(None)


def children_of(parent, *children, service='ec2', scope=None):
    """Read the children into a parent. Returns the messages and gaps."""
    async def action():
        await parent_of(*children)._fetch_children(parent, scope)
        return [entry['exception'] for entry in get_current_run_context().errors]

    return in_run(action, service)


def test_children_keep_their_order_and_not_the_order_of_the_answers():
    parent = {}
    children_of(parent, ('slow', {'seconds': 0.02}), ('fast', {}), ('slow', {}))
    assert list(parent) == ['slow', 'slow_count', 'fast', 'fast_count']
    assert list(parent['slow']) == ['Child0', 'Child2'] and parent['slow_count'] == 2


@pytest.mark.parametrize('name, service, region, expected', [
    ('rules', 'ec2', 'r-1', [('failed', 'ec2', 'ResourceFetchFailed.rules', 'r-1')]),
    ('rules', 'ec2', 'not a Region', [('failed', 'ec2', 'ResourceFetchFailed.rules', None)]),
    (None, 'ec2', 'r-1', [('failed', 'ec2', 'ResourceFetchFailed.Child0', 'r-1')]), ('rules', None, 'r-1', [])])
def test_a_child_that_fails_later_keeps_what_it_found(name, service, region, expected):
    parent, broken = {}, (name, {'problem': ValueError('synthetic')})
    messages, gaps = children_of(parent, broken, service=service, scope={'region': region})
    assert (parent if name is None else parent[name]) == {'Child0': {}} and gaps == expected
    assert len(messages) == 1 and 'synthetic' in messages[0]


def test_a_child_that_cannot_be_added_leaves_its_siblings():
    parent = {'rules': 'text of AWS'}
    _, gaps = children_of(parent, ('rules', {}), ('others', {}))
    assert gaps == [('failed', 'ec2', 'ResourceFetchFailed.rules', None)] and parent['others_count'] == 1


@pytest.mark.parametrize('broken', [{}, {'problem': ValueError('synthetic')}])
def test_nothing_under_the_name_of_a_child_is_no_obstacle(broken):
    parent = {'rules': None}
    messages, gaps = children_of(parent, ('rules', broken))
    assert parent == {'rules': {'Child0': {}}, 'rules_count': 1} and len(messages) == len(gaps) == len(broken)


def test_a_child_that_cannot_be_made_is_empty():
    parent = {'rules': None}
    children_of(parent, ('rules', {'__init__': Mock(side_effect=ValueError('synthetic'))}))
    assert parent == {'rules': {}, 'rules_count': 0}


def test_cancelling_reaches_all_children_before_it_goes_on():
    endless = {'seconds': 30, 'ended': []}

    async def action():
        reading = parent_of(('one', endless), ('two', endless))._fetch_children_of_all_resources(
            resources={'a': {}, 'b': {}}, scopes={'a': {}, 'b': {}})
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(reading, 0.05)
        return len(endless['ended']), get_current_run_context().errors

    assert in_run(action) == ((4, []), [])
