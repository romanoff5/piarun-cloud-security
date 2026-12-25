"""PCI-02A: a collector that fails never looks like an empty inventory (D-01), and timing never changes the result (D-06)."""
import asyncio
import json
import random
import time

import pytest

from ScoutSuite.core.run_context import RunContext, current_service
from ScoutSuite.providers.base.resources.base import CompositeResources, Resources
from ScoutSuite.providers.utils import map_concurrently
from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount


EC2 = {'ec2:GetEbsEncryptionByDefault': {'EbsEncryptionByDefault': True},
       'ec2:GetEbsDefaultKmsKeyId': {'KmsKeyId': 'alias/aws/ebs'}}


class Healthy(Resources):
    async def fetch_all(self):
        self['one'] = {'id': 'one'}


class BrokenOnCreation(Resources):
    def __init__(self, facade):
        raise TypeError('synthetic')

    async def fetch_all(self):
        raise AssertionError('never reached')


class BrokenOnFetch(Resources):
    async def fetch_all(self):
        self['partial'] = {'id': 'partial'}
        raise ValueError('synthetic')


class Unusable(Healthy):
    def __len__(self):
        raise RuntimeError('synthetic')


class Cancelled(Resources):
    async def fetch_all(self):
        raise asyncio.CancelledError()


def collect(*children):
    """Collect two parents with the given child classes, as a service does. Returns parents, gaps and errors."""
    class Parent(CompositeResources):
        _children = [(child, name) for name, child in children]

        async def fetch_all(self):
            self.update(a={}, b={})
            await self._fetch_children_of_all_resources(self, {'a': {}, 'b': {}})

    async def run():
        context = RunContext('aws').setup()
        current_service.set('ec2')
        try:
            parent = Parent(None)
            await parent.fetch_all()
            return dict(parent), list(context.collection_issues), [error['exception'] for error in context.errors]
        finally:
            await context.aclose()

    return asyncio.run(run())


@pytest.mark.parametrize('broken, kept', [
    (BrokenOnCreation, {}), (BrokenOnFetch, {'partial': {'id': 'partial'}}), (Unusable, {'one': {'id': 'one'}})])
def test_a_failing_child_leaves_a_gap_and_its_siblings(broken, kept):
    parents, issues, errors = collect(('volumes', broken), ('healthy', Healthy))
    assert issues == [{'status': 'failed', 'scope': 'ec2', 'reason_code': 'ResourceFetchFailed.volumes'}]
    assert len(errors) == 2 and all('volumes' in error and 'synthetic' in error for error in errors)
    for parent in parents.values():
        assert parent['healthy'] == {'one': {'id': 'one'}} and parent['healthy_count'] == 1
        assert parent.get('volumes') == kept


def test_healthy_children_leave_no_gap():
    parents, issues, errors = collect(('healthy', Healthy))
    assert parents['a'] == parents['b'] == {'healthy': {'one': {'id': 'one'}}, 'healthy_count': 1}
    assert issues == errors == []


def test_cancellation_is_not_a_result():
    with pytest.raises(asyncio.CancelledError):
        collect(('cancelled', Cancelled), ('healthy', Healthy))


def test_a_scan_with_a_failing_child_is_partial(tmp_path, monkeypatch):
    def broken(self, *_, **__):
        raise TypeError('synthetic')

    monkeypatch.setattr('ScoutSuite.providers.aws.resources.ec2.volumes.Volumes.__init__', broken)
    run = scanner.scan_aws(SyntheticAccount(EC2), ['ec2'], tmp_path, strict_completeness=True)
    status = run.results()['collection_status']
    assert (run.exit_code, status['status'], status['complete']) == (201, 'partial', False)
    assert any(issue['scope'] == 'ec2' and issue['reason_code'] == 'ResourceFetchFailed.volumes' for issue in status['issues'])


def test_results_keep_the_order_of_the_input():
    async def worker(number):
        await asyncio.sleep(0.02 if number % 3 == 0 else 0)
        if number == 4:
            raise ValueError('synthetic')
        return number

    assert asyncio.run(map_concurrently(worker, list(range(8)))) == [0, 1, 2, 3, 5, 6, 7]
    assert asyncio.run(map_concurrently(worker, [])) == []


def test_mapping_can_be_cancelled():
    async def run():
        task = asyncio.ensure_future(map_concurrently(lambda _: asyncio.sleep(60), [1, 2]))
        await asyncio.sleep(0)
        task.cancel()
        await task

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(run())


class SlowAccount(SyntheticAccount):
    """Answers after a different short time in every scan."""

    def __init__(self, answers, seed):
        super().__init__(answers)
        self.random = random.Random(seed)

    def answer(self, *request):
        time.sleep(self.random.random() / 50)
        return super().answer(*request)


def test_two_scans_with_other_timing_give_the_same_text(tmp_path):
    names = [f'queue-{number}' for number in range(8)]
    answers = {
        'sqs:ListQueues': {'QueueUrls': [f'https://sqs.eu-west-1.amazonaws.com/111111111111/{name}' for name in names]},
        'sqs:GetQueueAttributes': lambda request: {'Attributes': {
            'QueueArn': 'arn:aws:sqs:eu-west-1:111111111111:' + request['QueueUrl'].rpartition('/')[2],
            'CreatedTimestamp': '1700000000', 'LastModifiedTimestamp': '1700000000'}}}
    results = [scanner.scan_aws(SlowAccount(answers, seed), ['sqs'], tmp_path / str(seed)).results() for seed in (1, 2)]
    first, second = (json.dumps(result['services']['sqs']) for result in results)
    assert first == second and all(name in first for name in names)
