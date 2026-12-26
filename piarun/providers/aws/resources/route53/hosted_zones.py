"""The hosted zones of the account with their records."""
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class HostedZones(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.route53.get_hosted_zones(), self._parse_hosted_zone)

    async def _parse_hosted_zone(self, raw_zone):
        zone = picked(raw_zone, id='Id', name='Name', caller_reference='CallerReference', config='Config',
                      resource_record_set_count='ResourceRecordSetCount')
        zone['resource_record_sets'] = await self.facade.route53.get_resource_records(zone['id'])
        zone['arn'] = self._arn('route53', '', 'hosted-zone', zone['id'])  # The ID itself begins with /hostedzone/.
        return zone['id'], zone
