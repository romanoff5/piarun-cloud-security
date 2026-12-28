"""The configuration recorders of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.config.recorder_fields import recorder_fields
from piarun.providers.aws.resources.listed import ListedInRegion


class Recorders(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.config.get_recorders(self.region), self._parse_recorder)

    def _parse_recorder(self, raw_recorder):
        name = raw_recorder['name']
        return get_non_provider_id(name), {'name': name, 'region': self.region, **recorder_fields(raw_recorder)}
