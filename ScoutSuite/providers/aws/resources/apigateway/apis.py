"""REST, HTTP and WebSocket APIs in one shape, with the statuses that the rules read."""
import json

from ScoutSuite.providers.aws.facade.utils import IncompleteList
from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.utils import get_non_provider_id


def parse_policy(text):
    """(policy, status). GetRestApis returns the document with its quotes escaped a second time."""
    if not text:
        return {}, 'none'
    for candidate in (text, f'"{text}"'):
        try:
            policy = json.loads(candidate)
            policy = json.loads(policy) if isinstance(policy, str) else policy
        except (TypeError, ValueError):
            continue
        if isinstance(policy, dict):
            return policy, 'present'
    return {}, 'unknown'


def policy_restricts(policy, status):
    """Whether the resource policy limits who can call the API. None if that cannot be read.

    An unconditional Allow for everyone restricts nothing, unless a conditional Deny takes most of it back.
    """
    if status == 'none':
        return False
    statements = policy.get('Statement')
    statements = [statements] if isinstance(statements, dict) else statements
    if status != 'present' or not isinstance(statements, list) or not all(isinstance(row, dict) for row in statements):
        return None
    if any(row.get('Effect') == 'Deny' and row.get('Condition') for row in statements):
        return True
    return not any(row.get('Effect') == 'Allow' and not row.get('Condition') and (
        'NotPrincipal' in row or row.get('Principal') in ('*', {'AWS': '*'}, {'AWS': ['*']})) for row in statements)


def open_routes(api):
    """Routes that anyone can call without signing, a token or an authorizer."""
    routes = api['routes']
    if api['protocol'] == 'WEBSOCKET':
        # Authorization happens once, when the client connects.
        connect = [row for row in routes if row['route'] == '$connect']
        if routes and not connect:
            return ['$connect (not defined)']
        routes = connect
    return [row['route'] + (' (API key only)' if row['api_key_required'] else '') for row in routes
            # A CORS preflight request never carries credentials.
            if row['authorization'] in (None, 'NONE') and not row['route'].startswith('OPTIONS ')]


def authorization_status(api):
    """open, protected, private, policy_restricted, not_deployed or unknown."""
    if api['routes_status'] != 'complete':
        return 'unknown'
    if not api['open_routes']:
        return 'protected'
    if api['endpoint_types'] == ['PRIVATE']:
        return 'private'
    if api['stages_status'] == 'complete' and not api['stages']:
        return 'not_deployed'
    restricted = policy_restricts(api['policy'], api['policy_status'])
    return 'unknown' if restricted is None else 'policy_restricted' if restricted else 'open'


class Apis(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.apigateway.get_rest_apis(self.region):
            self._add(self._parse_rest_api(raw))
        for raw in await self.facade.apigateway.get_http_apis(self.region):
            self._add(self._parse_http_api(raw))

    def _add(self, api):
        api['open_routes'] = open_routes(api)
        api['authorization_status'] = authorization_status(api)
        self[api['id']] = api

    def _arn(self, path):
        return f'arn:{self.facade.partition}:apigateway:{self.region}::/{path}'

    @staticmethod
    def _status(items):
        return 'failed' if isinstance(items, IncompleteList) else 'complete'

    def _parse_rest_api(self, raw):
        endpoint = raw.get('endpointConfiguration') or {}
        policy, policy_status = parse_policy(raw.get('policy'))
        api = {
            'id': raw['id'], 'name': raw.get('name') or raw['id'], 'arn': self._arn('restapis/' + raw['id']),
            'region': self.region, 'protocol': 'REST', 'description': raw.get('description'),
            'created': str(raw.get('createdDate') or ''), 'version': raw.get('version'),
            'endpoint_types': endpoint.get('types') or [], 'vpc_endpoint_ids': endpoint.get('vpcEndpointIds') or [],
            'default_endpoint_enabled': raw.get('disableExecuteApiEndpoint') is not True,
            'security_policy': raw.get('securityPolicy'), 'api_key_source': raw.get('apiKeySource'),
            'policy': policy, 'policy_status': policy_status, 'cors': None,
            'warnings': raw.get('warnings') or [], 'tags': raw.get('tags') or {},
            'routes': sorted(({
                'route': f"{method} {resource.get('path')}", 'authorization': details.get('authorizationType'),
                'authorizer_id': details.get('authorizerId'), 'api_key_required': details.get('apiKeyRequired') is True,
                'scopes': details.get('authorizationScopes') or [],
            } for resource in raw['_resources'] for method, details in (resource.get('resourceMethods') or {}).items()),
                key=lambda row: row['route']),
            'routes_status': self._status(raw['_resources']), 'stages_status': self._status(raw['_stages']),
        }
        api['stages'] = dict(self._parse_rest_stage(api, stage) for stage in raw['_stages'])
        return api

    def _parse_http_api(self, raw):
        api = {
            'id': raw['ApiId'], 'name': raw.get('Name') or raw['ApiId'], 'arn': self._arn('apis/' + raw['ApiId']),
            'region': self.region, 'protocol': raw.get('ProtocolType'), 'description': raw.get('Description'),
            'created': str(raw.get('CreatedDate') or ''), 'version': raw.get('Version'),
            # These APIs have no private endpoint type and no resource policy.
            'endpoint_types': ['REGIONAL'], 'vpc_endpoint_ids': [],
            'default_endpoint_enabled': raw.get('DisableExecuteApiEndpoint') is not True,
            'security_policy': None, 'api_key_source': raw.get('ApiKeySelectionExpression'),
            'policy': {}, 'policy_status': 'none', 'cors': raw.get('CorsConfiguration'),
            'warnings': raw.get('Warnings') or [], 'tags': raw.get('Tags') or {},
            'routes': sorted(({
                'route': row.get('RouteKey'), 'authorization': row.get('AuthorizationType'),
                'authorizer_id': row.get('AuthorizerId'), 'api_key_required': row.get('ApiKeyRequired') is True,
                'scopes': row.get('AuthorizationScopes') or [],
            } for row in raw['_routes']), key=lambda row: str(row['route'])),
            'routes_status': self._status(raw['_routes']), 'stages_status': self._status(raw['_stages']),
        }
        api['stages'] = dict(self._parse_http_stage(api, stage) for stage in raw['_stages'])
        return api

    @staticmethod
    def _stage(api, name, **fields):
        # "$default" and "default" are two different stages.
        key = get_non_provider_id(name) if '$' in name else name
        levels = fields['execution_log_levels']
        fields['logging_status'] = (
            'enabled' if fields['access_log_destination'] or any(level in ('INFO', 'ERROR') for level in levels.values())
            else 'disabled')
        return key, {'id': key, 'name': name, 'arn': f"{api['arn']}/stages/{name}", 'api_id': api['id'],
                     'region': api['region'], 'protocol': api['protocol'], **fields}

    def _parse_rest_stage(self, api, raw):
        settings = raw.get('methodSettings') or {}
        cached = {name: row for name, row in settings.items() if row.get('cachingEnabled') is True}
        clear = sorted(name for name, row in cached.items() if row.get('cacheDataEncrypted') is not True)
        access = raw.get('accessLogSettings') or {}
        return self._stage(
            api, raw['stageName'], description=raw.get('description'), deployment_id=raw.get('deploymentId'),
            updated=str(raw.get('lastUpdatedDate') or ''),
            access_log_destination=access.get('destinationArn'), access_log_format=access.get('format'),
            execution_log_levels={name: row.get('loggingLevel') for name, row in settings.items() if row.get('loggingLevel')},
            data_trace_methods=sorted(name for name, row in settings.items() if row.get('dataTraceEnabled') is True),
            data_trace_status='enabled' if any(
                row.get('dataTraceEnabled') is True for row in settings.values()) else 'disabled',
            cache_status='disabled' if raw.get('cacheClusterEnabled') is not True or not cached else
            'unencrypted' if clear else 'encrypted',
            unencrypted_cache_methods=clear,
            throttling={name: {'burst': row.get('throttlingBurstLimit'), 'rate': row.get('throttlingRateLimit')}
                        for name, row in settings.items()},
            web_acl_arn=raw.get('webAclArn'),
            waf_status='private' if api['endpoint_types'] == ['PRIVATE'] else
            'associated' if raw.get('webAclArn') else 'none',
            client_certificate_id=raw.get('clientCertificateId'), xray_tracing=raw.get('tracingEnabled') is True,
            variable_names=raw['_variable_names'], tags=raw.get('tags') or {})

    def _parse_http_stage(self, api, raw):
        settings = {'default': raw.get('DefaultRouteSettings') or {}, **(raw.get('RouteSettings') or {})}
        access = raw.get('AccessLogSettings') or {}
        traced = sorted(name for name, row in settings.items() if row.get('DataTraceEnabled') is True)
        return self._stage(
            api, raw['StageName'], description=raw.get('Description'), deployment_id=raw.get('DeploymentId'),
            updated=str(raw.get('LastUpdatedDate') or ''),
            access_log_destination=access.get('DestinationArn'), access_log_format=access.get('Format'),
            execution_log_levels={name: row.get('LoggingLevel') for name, row in settings.items() if row.get('LoggingLevel')},
            data_trace_methods=traced, data_trace_status='enabled' if traced else 'disabled',
            # HTTP and WebSocket APIs have no cache and accept no web ACL.
            cache_status='not_supported', unencrypted_cache_methods=[],
            throttling={name: {'burst': row.get('ThrottlingBurstLimit'), 'rate': row.get('ThrottlingRateLimit')}
                        for name, row in settings.items()},
            web_acl_arn=None, waf_status='not_supported',
            client_certificate_id=raw.get('ClientCertificateId'), xray_tracing=False,
            variable_names=raw['_variable_names'], tags=raw.get('Tags') or {})
