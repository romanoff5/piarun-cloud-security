"""Each AWS service is asked for under a name that the SDK knows, so that a scan can read it."""
import asyncio
from unittest.mock import AsyncMock, MagicMock

from boto3.session import Session
import pytest

from piarun.providers.aws.catalogue.classes import CLASSES
from piarun.providers.aws.region_list import _offered
from tests.collection.account import GeneratedAccount
from tests.collection.record import scan
from tests.contract.aws_errors import denied


HOME = 'us-east-1'


def names_asked_for():
    """What the collectors of all services give to build_region_list. They get no Region, so they read nothing more."""
    facade = MagicMock(build_region_list=AsyncMock(return_value=[]))

    async def collect():
        for classes in CLASSES.values():
            try:
                await classes.collector(facade).fetch_all()
            except Exception:  # Services without Regions read something at once, and the facade has nothing for them.
                continue

    asyncio.run(collect())
    return sorted({call.args[0] for call in facade.build_region_list.call_args_list})


def test_the_sdk_has_regions_for_each_name():
    names = names_asked_for()
    assert {'ec2', 'eventbridge', 'msk', 'macie2'} <= set(names)
    sdk = Session(region_name=HOME)
    assert [name for name in names if not asyncio.run(_offered(sdk, name, 'aws'))] == []


def test_a_name_that_nobody_knows_is_an_error():
    with pytest.raises(ValueError, match='not supported by installed SDK: unknown'):
        asyncio.run(_offered(Session(region_name=HOME), 'unknown', 'aws'))


READ = pytest.mark.parametrize('service, resources, operation', [
    ('eventbridge', 'buses', 'events:ListEventBuses'), ('msk', 'clusters', 'kafka:ListClustersV2')])


@READ
def test_a_scan_reads_the_service(service, resources, operation):
    account = GeneratedAccount()
    code, inventory, gaps = scan([service], account)
    region, = inventory[service]['regions'].values()
    assert account.requests[operation] and region[resources]
    assert code == 0 and gaps == []


@READ
def test_a_refused_list_is_a_gap_and_not_an_empty_service(service, resources, operation):
    code, inventory, gaps = scan([service], GeneratedAccount(refused={operation: denied()}))
    region, = inventory[service]['regions'].values()
    assert region[resources] == {} and code == 200
    assert gaps == [[service, 'denied', operation.split(':')[1] + 'AccessDenied', region['id']]]
