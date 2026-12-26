"""What the facades of Classic Load Balancers and of ELBv2 share: one list for a Region, with details."""
import asyncio
from collections import defaultdict
from functools import partial

from piarun.providers.aws import IncompleteList, ec2_classic, get_and_set_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.listing import ListingFacade


class LoadBalancersFacade(ListingFacade):
    """A subclass names its service in `SCOPE` and the field with the VPC in `VPC_FIELD`."""

    VPC_FIELD = None

    def __init__(self, session=None):
        super().__init__(session)
        self._cache = {}
        self._cache_locks = defaultdict(asyncio.Lock)

    async def _listed(self, region: str) -> list:
        """The load balancers of a Region as AWS lists them."""
        raise NotImplementedError

    def _details(self, region: str) -> dict:
        """{field: function that asks AWS for its value, for one load balancer}"""
        raise NotImplementedError

    async def get_load_balancers(self, region: str, vpc: str) -> list:
        """The load balancers of one VPC. AWS is asked once for a Region."""
        return [balancer for balancer in await self._in_region(region) if balancer['VpcId'] == vpc]

    async def _in_region(self, region):
        """All load balancers of a Region. After a failure the next one who asks tries again."""
        async with self._cache_locks[region]:
            if region not in self._cache:
                try:
                    self._cache[region] = await self._with_details(region)
                except Exception as error:
                    self._failed(error, 'describe_load_balancers', region)
                    return IncompleteList()
            return self._cache[region]

    async def _with_details(self, region):
        balancers = await self._listed(region)
        for balancer in balancers:
            balancer['VpcId'] = balancer.get(self.VPC_FIELD) or ec2_classic
        if balancers:
            details = [partial(self._add_detail, field=field, read=read) for field, read in self._details(region).items()]
            await get_and_set_concurrently(details, balancers)
        return balancers

    async def _add_detail(self, balancer, field, read):
        try:
            balancer[field] = await run_concurrently(lambda: read(balancer))
        except Exception as error:
            self._detail_failed(balancer, field, error)

    def _detail_failed(self, balancer, field, error):
        report_failure(f'Failed to read {field} of the {self.SCOPE} load balancer {balancer.get("LoadBalancerName")}: '
                       f'{type(error).__name__}: {error}')
