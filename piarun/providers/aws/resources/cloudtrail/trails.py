"""The trails that CloudTrail lists in a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.cloudtrail.event_logging import add_event_logging
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class Trails(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.cloudtrail.get_trails(self.region), self._parse_trail)

    def _parse_trail(self, raw_trail):
        """A trail with all its settings, or only a link if another Region shows it whole."""
        name = raw_trail['Name']
        key = get_non_provider_id(name)
        trail = {'name': name, **picked(
            raw_trail, arn='TrailARN', is_organization_trail='IsOrganizationTrail', home_region='HomeRegion')}
        if raw_trail.get('IsMultiRegionTrail') and trail['home_region'] not in (None, self.region):
            trail.update(picked(raw_trail, HomeRegion='HomeRegion', TrailARN='TrailARN'))
            trail['scout_link'] = f'services.cloudtrail.regions.{trail["HomeRegion"]}.trails.{key}'
            return key, trail
        trail.update((field, value) for field, value in raw_trail.items() if field not in ('Name', 'S3BucketName'))
        bucket = raw_trail.get('S3BucketName')
        trail['bucket_id'] = None if bucket is None else get_non_provider_id(bucket)
        for setting in ('IsMultiRegionTrail', 'LogFileValidationEnabled'):
            trail.setdefault(setting, False)
        add_event_logging(trail)
        return key, trail
