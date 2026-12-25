"""Read-only configuration of Cognito user pools and identity pools."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade, status_of
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently

PAGE_SIZE = 60  # The largest page that both Cognito APIs accept. They have no default.


class CognitoPublicFacade(ListingFacade):
    SCOPE = 'cognito'

    async def get_user_pools(self, region):
        client = AWSFacadeUtils.get_client('cognito-idp', self.session, region)
        pools = await self._pages(client, region, 'list_user_pools', 'UserPools', MaxResults=PAGE_SIZE)
        await map_concurrently(self._add_user_pool_details, pools, region=region, client=client)
        return pools

    async def _add_user_pool_details(self, pool, region, client):
        response = await self._read(client, region, 'describe_user_pool', UserPoolId=pool['Id'])
        pool['_details'] = None if response is None else response['UserPool']
        # Names only. DescribeUserPoolClient returns the client secret together with the settings of a client,
        # and IAM cannot leave it out, so this scanner does not call it.
        clients = await self._pages(
            client, region, 'list_user_pool_clients', 'UserPoolClients', UserPoolId=pool['Id'], MaxResults=PAGE_SIZE)
        pool['_clients'], pool['_clients_status'] = clients, status_of(clients)

    async def get_identity_pools(self, region):
        client = AWSFacadeUtils.get_client('cognito-identity', self.session, region)
        pools = await self._pages(client, region, 'list_identity_pools', 'IdentityPools', MaxResults=PAGE_SIZE)
        await map_concurrently(self._add_identity_pool_details, pools, region=region, client=client)
        return pools

    async def _add_identity_pool_details(self, pool, region, client):
        pool['_details'] = await self._read(
            client, region, 'describe_identity_pool', IdentityPoolId=pool['IdentityPoolId'])
        pool['_roles'] = await self._read(client, region, 'get_identity_pool_roles', IdentityPoolId=pool['IdentityPoolId'])
