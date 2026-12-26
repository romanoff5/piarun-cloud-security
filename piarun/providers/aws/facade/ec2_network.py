"""Subnets and flow logs."""
import asyncio
from collections import defaultdict

from piarun.providers.aws import AWSFacadeUtils, IncompleteList
from piarun.providers.aws.facade.ec2_lists import EC2ListsFacade, detailed, list_or_gap, only


class EC2NetworkFacade(EC2ListsFacade):
    def __init__(self, session, owner_id: str):
        super().__init__(session, owner_id)
        self._flow_logs_cache = {}
        self._flow_logs_cache_locks = defaultdict(asyncio.Lock)

    async def get_flow_logs(self, region: str) -> list:
        """The flow logs of a Region. AWS is asked once, also if that fails: every subnet needs them."""
        async with self._flow_logs_cache_locks[region]:
            if region not in self._flow_logs_cache:
                reading = AWSFacadeUtils.get_all_pages('ec2', region, self.session, 'describe_flow_logs', 'FlowLogs')
                self._flow_logs_cache[region] = await list_or_gap(reading, region, 'describe_flow_logs')
            return self._flow_logs_cache[region]

    async def get_subnets(self, region: str, vpc: str) -> list:
        """The subnets of a VPC, each with the flow logs that record its traffic."""
        reading = self._every(region, 'describe_subnets', 'Subnets', Filters=only('vpc-id', vpc))
        return await detailed(reading, self._get_and_set_subnet_flow_logs, region)

    async def _get_and_set_subnet_flow_logs(self, subnet, region):
        logs = await self.get_flow_logs(region)
        recorded = (subnet['SubnetId'], subnet['VpcId'])  # A log of the VPC covers its subnets.
        subnet['flow_logs'] = [log for log in logs if log.get('ResourceId') in recorded]
        subnet['flow_logs_inventory_status'] = 'failed' if isinstance(logs, IncompleteList) else 'complete'
