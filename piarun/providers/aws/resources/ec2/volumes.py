"""The EBS volumes of a Region."""
from piarun.providers.aws import get_name
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


class Volumes(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.ec2.get_volumes(self.region), self._parse_volume)

    def _parse_volume(self, raw):
        volume = renamed(raw, id='VolumeId')
        get_name(raw, volume, 'VolumeId')
        volume['arn'] = self._arn('ec2', self.facade.owner_id, 'volume', volume['id'])
        return volume['id'], volume
