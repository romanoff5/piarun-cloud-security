"""Keys of AWS KMS, their policies, aliases, rotation and grants."""
import json

from piarun.providers.aws import AWSFacadeUtils, IncompleteList, get_and_set_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.kms_grants import KMSGrantsFacade
from piarun.providers.aws.facade.listings import every_page


def _policy_facts(text):
    """The policy of a key and its status. Text that is no policy document is not an absent policy."""
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        return {'policy_collection_status': 'partial'}
    return {'policy': parsed, 'policy_collection_status': 'complete'}


def _report(operation, place, error):
    report_failure(f'KMS {operation} failed for {place}: {type(error).__name__}: {error}')


class KMSFacade(KMSGrantsFacade):
    async def get_keys(self, region: str) -> list:
        """Every key with its policy, metadata and aliases. A detail that cannot be read is left out, and the key stays."""
        keys = await self._listed_keys(region)
        await get_and_set_concurrently([self._add_policy, self._add_metadata, self._add_aliases], keys, region=region)
        return keys

    async def _listed_keys(self, region):
        try:
            return await AWSFacadeUtils.get_all_pages('kms', region, self.session, 'list_keys', 'Keys')
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('kms', error, 'ListKeys', region)
            _report('ListKeys', region, error)
            return IncompleteList()

    async def get_key_rotation_status(self, region: str, key_id: str) -> dict | None:
        """The answer of AWS, or None if there is none."""
        try:
            return await self._ask(region, 'get_key_rotation_status', KeyId=key_id)
        except Exception as error:
            _report('GetKeyRotationStatus', f'{key_id} in {region}', error)
            return None

    async def _ask(self, region, method, **parameters):
        client = self._client(region)
        return await run_concurrently(lambda: getattr(client, method)(**parameters))

    async def _add_policy(self, key, region):
        try:
            answer = await self._ask(region, 'get_key_policy', KeyId=key['KeyId'], PolicyName='default')
            key.update(_policy_facts(answer['Policy']))
        except Exception as error:
            key['policy_collection_status'] = 'failed'
            _report('GetKeyPolicy', f'{key.get("KeyId")} in {region}', error)

    async def _add_metadata(self, key, region):
        try:
            key['metadata'] = await self._ask(region, 'describe_key', KeyId=key['KeyId'])
        except Exception as error:
            _report('DescribeKey', f'{key.get("KeyId")} in {region}', error)

    async def _add_aliases(self, key, region):
        try:
            key['aliases'] = await every_page(self._client(region), 'list_aliases', 'Aliases', KeyId=key['KeyId'])
        except Exception as error:
            _report('ListAliases', f'{key.get("KeyId")} in {region}', error)
