"""Lists of a Region that several VPCs ask for, and lists that some accounts do not have."""
import asyncio
from collections.abc import Awaitable, Callable

from piarun.providers.aws.gaps import error_code

NOT_IN_THIS_ACCOUNT = 'InvalidParameterValue'


async def once_for_region(cache: dict, locks: dict, region: str, read: Callable[[str], Awaitable[list]]) -> list:
    """The entry of the Region in `cache`, from `await read(region)` if there is none yet.

    The VPCs of a Region ask at the same time, so they wait for the first one. An error of `read` is raised and nothing
    is kept, so that the next one tries again.
    """
    async with locks.setdefault(region, asyncio.Lock()):
        if region not in cache:
            cache[region] = await read(region)
        return cache[region]


def in_vpc(entries: list, vpc: str) -> list:
    """The entries of one VPC. One whose VPC could not be read is in none; that failure has its own gap."""
    return [entry for entry in entries if entry.get('VpcId') == vpc]


async def empty_if_not_offered(reading: Awaitable[list]) -> list:
    """The list that is being read, or [] if AWS says that this account has no resources of the kind.

    That is an answer and no failure: newer accounts do not have every kind of group.
    """
    try:
        return await reading
    except Exception as error:
        if error_code(error) == NOT_IN_THIS_ACCOUNT:
            return []
        raise
