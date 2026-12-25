"""API Gateway: collection through the real SDK models, normalisation, and rules on collected resources."""
import json
from types import SimpleNamespace
from unittest.mock import patch

import boto3
import pytest
from botocore.stub import Stubber

from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.facade.apigateway import APIGatewayFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.aws.resources.apigateway.apis import Apis
from ScoutSuite.providers.aws.resources.apigateway.domains import Domains, tls_status
from tests.fixtures import ROOT
from tests.test_p6b_danger_rules import REGION, evaluate, regional

SECRET = 'DO_NOT_LEAK_VALUE_123'
OPEN = {'Effect': 'Allow', 'Principal': '*', 'Action': 'execute-api:Invoke', 'Resource': '*'}


def method(authorization='NONE', **changes):
    return {'authorizationType': authorization, 'apiKeyRequired': False, **changes}


def rest_api(methods=None, stages=None, statements=None, types=('REGIONAL',)):
    # AWS returns the policy document with escaped quotes.
    policy = {'policy': json.dumps(json.dumps({'Statement': statements}))[1:-1]} if statements else {}
    return ({'id': 'r1', 'name': '<b>orders</b>', 'endpointConfiguration': {'types': list(types)}, 'tags': {'owner': 'team'},
             **policy},
            [{'stageName': 'prod', **stage} for stage in ([{}] if stages is None else stages)],
            [{'id': 'x', 'path': '/orders', 'resourceMethods': methods or {'GET': method()}}])


def http_api(routes=None, protocol='HTTP', **stage):
    return ({'ApiId': 'h1', 'Name': 'web', 'ProtocolType': protocol, 'RouteSelectionExpression': '$request.path'},
            [{'StageName': '$default', **stage}],
            routes or [{'RouteKey': 'GET /', 'AuthorizationType': 'NONE'}])


def collect(rest=None, http=None, domains=(), fail=()):
    """Run the collectors against stubbed SDK clients. Return (services, collection issues)."""
    clients = {name: boto3.client(name, region_name=REGION, aws_access_key_id='synthetic', aws_secret_access_key='synthetic')
               for name in ('apigateway', 'apigatewayv2')}
    stubs = {name: Stubber(client) for name, client in clients.items()}

    def answer(service, operation, response, expected):
        if operation in fail:
            stubs[service].add_client_error(operation, 'AccessDeniedException', expected_params=expected)
        else:
            stubs[service].add_response(operation, response, expected)

    answer('apigateway', 'get_rest_apis', {'items': [rest[0]] if rest else []}, {})
    if rest and 'get_rest_apis' not in fail:
        answer('apigateway', 'get_stages', {'item': rest[1]}, {'restApiId': 'r1'})
        # Two pages: the second one must not be lost.
        answer('apigateway', 'get_resources', {'items': rest[2], 'position': 'next'},
               {'restApiId': 'r1', 'embed': ['methods']})
        if 'get_resources' not in fail:
            answer('apigateway', 'get_resources', {'items': [{'id': 'y', 'path': '/'}]},
                   {'restApiId': 'r1', 'embed': ['methods'], 'position': 'next'})
    answer('apigatewayv2', 'get_apis', {'Items': [http[0]] if http else []}, {})
    if http:
        answer('apigatewayv2', 'get_stages', {'Items': http[1]}, {'ApiId': 'h1'})
        answer('apigatewayv2', 'get_routes', {'Items': http[2]}, {'ApiId': 'h1'})
    answer('apigateway', 'get_domain_names', {'items': list(domains)}, {})
    for stub in stubs.values():
        stub.activate()

    facade = SimpleNamespace(partition='aws', apigateway=APIGatewayFacade(None))
    context = RunContext('aws').setup()
    try:
        with patch.object(AWSFacadeUtils, 'get_client', side_effect=lambda service, *_: clients[service]):
            apis, names = Apis(facade, REGION), Domains(facade, REGION)
            context.loop.run_until_complete(apis.fetch_all())
            context.loop.run_until_complete(names.fetch_all())
        issues = list(context.collection_issues)
    finally:
        context.cleanup()
    for stub in stubs.values():
        stub.assert_no_pending_responses()
    return {'apigateway': regional(apis=dict(apis), domains=dict(names))}, issues


def rest(*args, **kwargs):
    return collect(rest_api(*args, **kwargs))[0]


def http(*args, **kwargs):
    return collect(http=http_api(*args, **kwargs))[0]


def domain(policy):
    return collect(domains=[{'domainName': 'api.example.com', 'securityPolicy': policy}])[0]


def settings(**values):
    return [{'methodSettings': {'*/*': values}}]


def only(services, kind='apis'):
    item, = services['apigateway']['regions'][REGION][kind].values()
    return item


CONDITION = {'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}
CACHE = {'cacheClusterEnabled': True}
CASES = {
    'apigateway-api-without-authorization': (rest(), [
        rest({'GET': method('AWS_IAM'), 'OPTIONS': method()}), rest(types=['PRIVATE']), rest(stages=[]),
        rest(statements=[{**OPEN, 'Condition': CONDITION}]),
        http([{'RouteKey': 'GET /', 'AuthorizationType': 'JWT', 'AuthorizerId': 'a1'}])], 1),
    'apigateway-stage-without-logging': (rest(), [
        rest(stages=settings(loggingLevel='ERROR')), http(AccessLogSettings={'DestinationArn': 'arn:logs'})], 1),
    'apigateway-stage-without-waf': (rest(), [rest(stages=[{'webAclArn': 'arn:acl'}]), rest(types=['PRIVATE'])], 1),
    'apigateway-stage-cache-unencrypted': (
        rest(stages=[{**CACHE, **settings(cachingEnabled=True)[0]}]),
        [rest(), rest(stages=[{**CACHE, **settings(cachingEnabled=True, cacheDataEncrypted=True)[0]}])], 1),
    'apigateway-stage-data-tracing': (rest(stages=settings(dataTraceEnabled=True)), [rest(), http()], 1),
    'apigateway-domain-weak-tls': (domain('TLS_1_0'), [
        domain('TLS_1_2'), domain('SecurityPolicy_TLS13_1_3_2025_09')], 1),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rule_flags_only_the_weak_resource(rule, tmp_path):
    vulnerable, secure, expected = CASES[rule]
    finding, = evaluate(rule, vulnerable, tmp_path).values()
    assert finding['flagged_items'] == expected and all(item.startswith('apigateway.regions.') for item in finding['items'])
    for services in secure:
        assert [row['items'] for row in evaluate(rule, services, tmp_path).values()] == [[]]
    empty = regional(apis={}, domains={})
    finding, = evaluate(rule, {'apigateway': empty}, tmp_path).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] != 'incomplete'
    finding, = evaluate(rule, {'apigateway': empty}, tmp_path, collection_issue=True).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] == 'incomplete'


@pytest.mark.parametrize('failed,kept', [
    ('get_rest_apis', ['h1']), ('get_resources', ['h1', 'r1']), ('get_stages', ['h1', 'r1']), ('get_routes', ['h1', 'r1'])])
def test_a_denied_read_is_a_gap_and_never_a_secure_api(failed, kept, tmp_path):
    services, issues = collect(rest_api(), http_api(), fail=[failed])
    assert sorted(services['apigateway']['regions'][REGION]['apis']) == kept
    assert issues and {(row['scope'], row['status'], row['region']) for row in issues} == {('apigateway', 'denied', REGION)}
    if failed == 'get_resources':
        api = services['apigateway']['regions'][REGION]['apis']['r1']
        assert (api['routes_status'], api['authorization_status']) == ('failed', 'unknown')
        finding, = evaluate('apigateway-api-without-authorization', services, tmp_path).values()
        assert finding['evaluation_summary']['counts']['unknown'] == 1 and finding['assessment_status'] == 'incomplete'


def test_stage_variables_keep_names_and_lose_values():
    services, issues = collect(rest_api(stages=[{'variables': {'dbPassword': SECRET}}]),
                               http_api(StageVariables={'token': SECRET}))
    assert not issues and SECRET not in json.dumps(services)
    names = {key: [stage['variable_names'] for stage in api['stages'].values()]
             for key, api in services['apigateway']['regions'][REGION]['apis'].items()}
    assert names == {'r1': [['dbPassword']], 'h1': [['token']]}


def test_every_page_and_identifier_is_kept():
    api = only(rest({'GET': method(apiKeyRequired=True), 'POST': method('CUSTOM', authorizerId='a1')}))
    assert api['open_routes'] == ['GET /orders (API key only)']
    assert [row['route'] for row in api['routes']] == ['GET /orders', 'POST /orders']
    assert api['arn'] == f'arn:aws:apigateway:{REGION}::/restapis/r1'
    assert api['stages']['prod']['arn'] == api['arn'] + '/stages/prod' and api['tags'] == {'owner': 'team'}


@pytest.mark.parametrize('statements,status', [
    ([OPEN], 'open'), ([{**OPEN, 'Principal': {'AWS': ['*']}}], 'open'),
    ([OPEN, {**OPEN, 'Effect': 'Deny', 'Condition': {'NotIpAddress': CONDITION['IpAddress']}}], 'policy_restricted'),
    ([OPEN, {**OPEN, 'Effect': 'Deny', 'Condition': CONDITION}], 'open'),  # Refuses one network and nobody else.
    ([{**OPEN, 'Principal': {'AWS': '222222222222'}}], 'policy_restricted'), (['malformed'], 'unknown')])
def test_resource_policy_decides_whether_an_open_route_is_public(statements, status):
    api = only(rest(statements=statements))
    assert api['policy_status'] == 'present' and api['authorization_status'] == status


@pytest.mark.parametrize('routes,open_routes', [
    ([{'RouteKey': '$connect', 'AuthorizationType': 'AWS_IAM'}, {'RouteKey': 'send', 'AuthorizationType': 'NONE'}], []),
    ([{'RouteKey': '$connect', 'AuthorizationType': 'NONE'}], ['$connect']),
    ([{'RouteKey': 'send', 'AuthorizationType': 'NONE'}], ['$connect (not defined)'])])
def test_websocket_authorization_is_decided_at_connect(routes, open_routes):
    assert only(http(routes, protocol='WEBSOCKET'))['open_routes'] == open_routes


def test_unknown_tls_policy_is_not_called_secure(tmp_path):
    assert (tls_status(None), tls_status('SecurityPolicy_FUTURE')) == ('unknown', 'unknown')
    services = domain('TLS_1_2')
    only(services, 'domains')['tls_status'] = 'unknown'
    finding, = evaluate('apigateway-domain-weak-tls', services, tmp_path).values()
    assert finding['evaluation_summary']['counts']['unknown'] == 1


def test_partials_escape_every_value():
    for name in ('apis', 'domains'):
        text = (ROOT / f'ScoutSuite/output/data/html/partials/aws/services.apigateway.regions.id.{name}.html').read_text(
            encoding='utf-8')
        assert '{{{' not in text and 'href' not in text and f'single_apigateway_{name[:-1]}_template' in text
