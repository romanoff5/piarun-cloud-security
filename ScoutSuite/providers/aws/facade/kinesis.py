"""Read-only configuration of Kinesis data streams. Records are never read."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently


class KinesisFacade(ListingFacade):
    SCOPE = 'kinesis'

    async def get_streams(self, region):
        client = AWSFacadeUtils.get_client('kinesis', self.session, region)
        names = await self._pages(client, region, 'list_streams', 'StreamNames')
        return await map_concurrently(self._describe, names, region=region, client=client)

    async def _describe(self, name, region, client):
        response = await self._read(client, region, 'describe_stream_summary', StreamName=name)
        details = None if response is None else response['StreamDescriptionSummary']
        policy = None
        if details is not None:
            policy = await self._read(client, region, 'get_resource_policy', ResourceARN=details['StreamARN'])
        return {'name': name, 'details': details, 'policy': policy}
