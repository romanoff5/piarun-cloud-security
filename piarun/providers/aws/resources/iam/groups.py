"""The groups of an account."""
from piarun.providers.aws.resources.iam.listed import IAMList

RENAMED = (('GroupId', 'id'), ('GroupName', 'name'), ('Arn', 'arn'))


class Groups(IAMList):
    async def fetch_all(self):
        await self._keep(self.facade.iam.get_groups(), self._parse_group)

    def _parse_group(self, raw_group):
        group = dict(raw_group)
        group.update({target: group.pop(source) for source, target in RENAMED})
        group['users'] = group.pop('Users', None)  # None: AWS did not say who is in the group.
        return group['id'], group
