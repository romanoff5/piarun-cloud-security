"""The KMS keys of a Region, each with its aliases and grants."""
from piarun.providers.aws import AWSCompositeResources, RegionResources, get_non_provider_id, map_concurrently
from piarun.providers.aws.resources.kms.grants import Grants
from piarun.providers.aws.resources.kms.key_facts import add_rotation, described


def _aliases_of(raw_key):
    return [{'id': get_non_provider_id(alias['AliasArn']), 'name': alias['AliasName'].removeprefix('alias/'),
             'arn': alias['AliasArn'], 'key_id': alias.get('TargetKeyId')}
            for alias in raw_key.get('aliases') or [] if alias.get('AliasArn') and alias.get('AliasName')]


class Keys(RegionResources, AWSCompositeResources):
    _children = [(Grants, 'grants')]

    async def fetch_all(self):
        self.update(await map_concurrently(self._parse_key, await self.facade.kms.get_keys(self.region)))
        await self._fetch_children_of_all_resources(
            resources=self, scopes={key_id: {'region': self.region, 'key_id': key_id} for key_id in self})
        for key_id, key in self.items():
            key['grants_collection_status'] = self._grants_status(key_id)

    async def _parse_key(self, raw_key):
        key = described(raw_key)
        await add_rotation(key, self.facade.kms, self.region)
        return key['id'], {**key, 'aliases': _aliases_of(raw_key)}

    def _grants_status(self, key_id):
        """Whether all grants were read. Without this, a refused list would look like a key without grants."""
        statuses = getattr(self.facade.kms, 'grants_collection_status', None)
        return statuses.get((self.region, key_id), 'unknown') if isinstance(statuses, dict) else 'unknown'
