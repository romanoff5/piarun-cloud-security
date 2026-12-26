from ScoutSuite.bridge.aws_base import AWSResources, format_arn, get_name
from ScoutSuite.providers.aws.facade.base import AWSFacade


class Volumes(AWSResources):
    def __init__(self, facade: AWSFacade, region: str):
        super().__init__(facade)
        self.region = region
        self.partition = facade.partition
        self.service = 'ec2'
        self.resource_type = 'volume'

    async def fetch_all(self):
        raw_volumes = await self.facade.ec2.get_volumes(self.region)
        for raw_volume in raw_volumes:
            name, resource = self._parse_volume(raw_volume)
            self[name] = resource

    def _parse_volume(self, raw_volume):
        raw_volume['id'] = raw_volume.pop('VolumeId')
        raw_volume['name'] = get_name(raw_volume, raw_volume, 'id')
        raw_volume['arn'] = format_arn(self.partition, self.service, self.region,
                                       self.facade.owner_id, f"{self.resource_type}/{raw_volume.get('id')}")
        return raw_volume['id'], raw_volume
