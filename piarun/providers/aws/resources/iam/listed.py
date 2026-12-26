"""What users, groups, roles and policies have in common: a list of the facade, kept by the IDs of AWS."""
from piarun.providers.aws import AWSResources


class IAMList(AWSResources):
    async def _keep(self, reading, parse):
        """Add every entry. If one cannot be parsed, none is added (X-45). The first of two with one ID counts."""
        for key, resource in [parse(raw) for raw in await reading]:
            self.setdefault(key, resource)
