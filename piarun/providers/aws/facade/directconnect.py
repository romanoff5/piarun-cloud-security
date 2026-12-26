"""Connections of AWS Direct Connect."""
from piarun.providers.aws import AWSFacadeUtils
from piarun.providers.aws.facade.listing import ListingFacade


class DirectConnectFacade(ListingFacade):
    SCOPE = 'directconnect'

    async def get_connections(self, region: str) -> list:
        """The connections of a Region, from one request."""
        direct_connect = AWSFacadeUtils.get_client('directconnect', self.session, region)
        if direct_connect is None:
            return []
        answer = await self._read(direct_connect, None, 'describe_connections')  # Its gap has no Region.
        return [] if answer is None else answer['connections']
