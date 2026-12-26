"""Connections of AWS Direct Connect."""
from functools import partial

from piarun.providers.aws import AWSFacadeUtils, IncompleteList, run_concurrently
from piarun.providers.aws.facade.listing import ListingFacade


class DirectConnectFacade(ListingFacade):
    SCOPE = 'directconnect'

    async def get_connections(self, region: str) -> list:
        """The connections of a Region. The SDK has no paginator for this list."""
        direct_connect = AWSFacadeUtils.get_client('directconnect', self.session, region)
        if direct_connect is None:
            return []
        found, place = [], {}
        try:
            while True:
                answer = await run_concurrently(partial(direct_connect.describe_connections, **place))
                found.extend(answer['connections'])
                following = {'nextToken': answer['nextToken']} if answer.get('nextToken') else {}
                if not following:
                    return found
                if following == place:
                    raise ValueError('The same page token was returned twice')
                place = following
        except Exception as error:
            self._failed(error, 'describe_connections', None)
            return IncompleteList(found)
