"""The record of collection notices what it is there for: each test breaks today's collector in one way."""
import pytest

from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from tests.collection import record


def broken(monkeypatch, change=lambda found: found, arguments=lambda options: options, times=1):
    """Every listing with get_all_pages() gets a fault: in what it returns, in what it asks for, or in how often it asks."""
    listing = AWSFacadeUtils.get_all_pages

    async def faulty(*position, **options):
        for _ in range(times):
            found = await listing(*position, **arguments(options))
        return change(found)

    monkeypatch.setattr(AWSFacadeUtils, 'get_all_pages', staticmethod(faulty))


def noticed(service, part):
    """What differs from the record of a complete account."""
    now = record.whole(service)
    return list(record.differences(record.recorded(service)[part], now[part]))


def without(name):
    return lambda found: [{key: value for key, value in item.items() if key != name} for item in found]


@pytest.mark.parametrize('fault', [
    lambda found: found[:-1],
    lambda found: found[:len(found) // 2],
    lambda found: [],
    without('Encrypted'),
    lambda found: [{**item, 'Encrypted': not item['Encrypted']} if 'Encrypted' in item else item for item in found]],
    ids=['last resource lost', 'second page lost', 'nothing found', 'field lost', 'value wrong'])
def test_a_loss_is_noticed(monkeypatch, fault):
    assert noticed('efs', 'resources') == []
    broken(monkeypatch, change=fault)
    assert noticed('efs', 'resources')


def test_data_of_another_resource_is_noticed(monkeypatch):
    broken(monkeypatch, arguments=lambda options: {name: 'Id-11' for name in options})
    assert noticed('route53', 'resources')


def test_an_additional_request_is_noticed(monkeypatch):
    broken(monkeypatch, times=2)
    assert noticed('efs', 'resources') == []
    assert noticed('efs', 'requests')


def test_a_lost_gap_is_noticed(monkeypatch):
    monkeypatch.setattr(RunContext, 'record_collection_issue', lambda *position, **options: None)
    refused = record.refusals('efs', ['efs:DescribeFileSystems'])
    assert refused['efs:DescribeFileSystems'] != record.recorded('efs')['refused']['efs:DescribeFileSystems']
