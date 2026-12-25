"""Read-only API Gateway configuration (REST, HTTP and WebSocket APIs, custom domain names).

API keys and client certificates are never requested. Stage variables are returned by the stage
calls and can hold secrets, so only their names leave this module.
"""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently


class APIGatewayFacade(ListingFacade):
    SCOPE = 'apigateway'

    async def get_rest_apis(self, region):
        client = AWSFacadeUtils.get_client('apigateway', self.session, region)
        apis = await self._pages(client, region, 'get_rest_apis', 'items')
        await map_concurrently(self._add_rest_details, apis, region=region, client=client)
        return apis

    async def get_http_apis(self, region):
        """HTTP and WebSocket APIs."""
        client = AWSFacadeUtils.get_client('apigatewayv2', self.session, region)
        apis = await self._pages(client, region, 'get_apis', 'Items')
        await map_concurrently(self._add_http_details, apis, region=region, client=client)
        return apis

    async def get_domain_names(self, region):
        client = AWSFacadeUtils.get_client('apigateway', self.session, region)
        return await self._pages(client, region, 'get_domain_names', 'items')

    async def _add_rest_details(self, api, region, client):
        api['_stages'] = self._without_variable_values(
            await self._pages(client, region, 'get_stages', 'item', restApiId=api['id']), 'variables')
        api['_resources'] = await self._pages(
            client, region, 'get_resources', 'items', restApiId=api['id'], embed=['methods'])

    async def _add_http_details(self, api, region, client):
        api['_stages'] = self._without_variable_values(
            await self._pages(client, region, 'get_stages', 'Items', ApiId=api['ApiId']), 'StageVariables')
        api['_routes'] = await self._pages(client, region, 'get_routes', 'Items', ApiId=api['ApiId'])

    @staticmethod
    def _without_variable_values(stages, field):
        for stage in stages:
            stage['_variable_names'] = sorted(stage.pop(field, None) or {})
        return stages
