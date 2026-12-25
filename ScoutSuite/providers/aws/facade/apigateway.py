"""Read-only API Gateway configuration (REST, HTTP and WebSocket APIs, custom domain names).

API keys and client certificates are never requested. Stage variables are returned by the stage
calls and can hold secrets, so only their names leave this module.
"""
from ScoutSuite.core.console import print_exception
from ScoutSuite.providers.aws.facade.basefacade import AWSBaseFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList
from ScoutSuite.providers.utils import map_concurrently, run_concurrently

SCOPE = 'apigateway'


class APIGatewayFacade(AWSBaseFacade):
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
        api['_stages'] = await self._stages(client, region, restApiId=api['id'])
        api['_resources'] = await self._pages(
            client, region, 'get_resources', 'items', restApiId=api['id'], embed=['methods'])

    async def _add_http_details(self, api, region, client):
        api['_stages'] = self._without_variable_values(
            await self._pages(client, region, 'get_stages', 'Items', ApiId=api['ApiId']), 'StageVariables')
        api['_routes'] = await self._pages(client, region, 'get_routes', 'Items', ApiId=api['ApiId'])

    async def _stages(self, client, region, **parameters):
        """The REST stage list has no pages."""
        try:
            response = await run_concurrently(lambda: client.get_stages(**parameters))
        except Exception as e:
            return self._failed(e, 'get_stages', region)
        return self._without_variable_values(response.get('item') or [], 'variables')

    @staticmethod
    def _without_variable_values(stages, field):
        for stage in stages:
            stage['_variable_names'] = sorted(stage.pop(field, None) or {})
        return stages

    async def _pages(self, client, region, method, key, **parameters):
        if client is None:
            return IncompleteList()  # Recorded when the client could not be created.

        def collect():
            pages = client.get_paginator(method).paginate(**parameters)
            return [item for page in pages for item in page.get(key) or []]
        try:
            return await run_concurrently(collect)
        except Exception as e:
            return self._failed(e, method, region)

    @staticmethod
    def _failed(error, method, region):
        operation = ''.join(part.title() for part in method.split('_'))
        AWSFacadeUtils.record_listing_failure(SCOPE, error, operation, region=region)
        print_exception(f'Failed to read API Gateway configuration ({operation}): {error}')
        return IncompleteList()
