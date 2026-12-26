"""What users, groups, roles and policies have in common: a list of the facade, kept by the IDs of AWS."""
from piarun.providers.aws import AWSResources


def shown_tags(raw):
    """The tags of a user or role as the report shows them: nothing if there are none, or if they are unknown."""
    tags = (raw.get('tags') or {}).get('Tags')
    return {'Tags': tags} if tags else {}


class IAMList(AWSResources):
    async def _keep(self, reading, parse):
        """Add every entry. An entry without its ID is an error of the whole list. The first of two with one ID counts."""
        for key, resource in [parse(raw) for raw in await reading]:
            self.setdefault(key, resource)
