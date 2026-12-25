"""Read-only configuration of EventBridge event buses, their rules and targets."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently

# A target can also hold a constant input, headers and query strings, which can contain secrets.
TARGET_FIELDS = ('Id', 'Arn', 'RoleArn', 'DeadLetterConfig', 'RetryPolicy')


class EventBridgeFacade(ListingFacade):
    SCOPE = 'eventbridge'

    async def get_event_buses(self, region):
        client = AWSFacadeUtils.get_client('events', self.session, region)
        buses = await self._pages(client, region, 'list_event_buses', 'EventBuses')
        for bus in buses:
            bus['_rules'] = await self._pages(client, region, 'list_rules', 'Rules', EventBusName=bus['Name'])
            await map_concurrently(self._add_targets, bus['_rules'], region=region, client=client, bus=bus['Name'])
        return buses

    async def _add_targets(self, rule, region, client, bus):
        rule['_targets'] = await self._pages(
            client, region, 'list_targets_by_rule', 'Targets', Rule=rule['Name'], EventBusName=bus)
        for target in rule['_targets']:
            for field in set(target) - set(TARGET_FIELDS):
                del target[field]
