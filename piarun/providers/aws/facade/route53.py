"""Registered domains, and the hosted zones of Route 53 with their records."""
from piarun.providers.aws import AWSFacadeUtils, IncompleteList
from piarun.providers.aws.facade.listing import ListingFacade


class Route53Facade(ListingFacade):
    SCOPE = 'route53'

    async def get_domains(self, region: str) -> list:
        try:
            return await AWSFacadeUtils.get_all_pages('route53domains', region, self.session, 'list_domains', 'Domains')
        except Exception as error:
            self._failed(error, 'list_domains', region)
            return IncompleteList()

    async def get_hosted_zones(self) -> list | None:
        """The zones of the account, or None after a failure that is no refusal."""
        return await self._list('list_hosted_zones', 'HostedZones')

    async def get_resource_records(self, hosted_zone_id: str) -> list | None:
        """The records of one zone, or None after a failure that is no refusal."""
        return await self._list('list_resource_record_sets', 'ResourceRecordSets', HostedZoneId=hosted_zone_id)

    async def _list(self, operation, key, **parameters):
        try:
            return await AWSFacadeUtils.get_all_pages('route53', None, self.session, operation, key, **parameters)
        except Exception as error:
            self._failed(error, operation, None)
            return None
