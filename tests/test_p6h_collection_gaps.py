"""A failed listing must never look like an empty inventory, and two scans must not share one."""
import ast
import asyncio
import copy
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from botocore.exceptions import ClientError

from tests.rule_runs import run_rules
from ScoutSuite.core.run_context import RunContext, current_service
from ScoutSuite.providers.aws.facade import (
    acm, cloudformation, ec2, efs, elasticache, elb, elbv2, iam, kms, redshift, route53, s3, ses, sns)
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList
from ScoutSuite.providers.aws.provider import AWSProvider
from ScoutSuite.providers.aws.resources.ec2.vpcs import Ec2Vpcs
from ScoutSuite.providers.aws.resources.elasticache.vpcs import ElastiCacheVpcs
from ScoutSuite.providers.aws.resources.elb.vpcs import ELBVpcs
from ScoutSuite.providers.aws.resources.elbv2.vpcs import ELBv2Vpcs
from ScoutSuite.providers.aws.resources.rds.vpcs import RDSVpcs
from ScoutSuite.providers.aws.resources.redshift.vpcs import RedshiftVpcs
from ScoutSuite.providers.aws.resources.vpc.vpcs import RegionalVpcs
from ScoutSuite.providers.base.services import BaseServicesConfig
from tests.fixtures import ROOT
from tests.test_p6b_danger_rules import DEFAULT, assume, evaluate, role

REGION = 'eu-west-1'
FACADES = ROOT / 'ScoutSuite/providers/aws/facade'
LISTINGS = [
    (acm.AcmFacade, 'get_certificates', [REGION]), (cloudformation.CloudFormation, 'get_stacks', [REGION]),
    *[(ec2.EC2Facade, name, [REGION]) for name in ('get_vpcs', 'get_images', 'get_volumes', 'get_snapshots')],
    *[(ec2.EC2Facade, name, [REGION, 'vpc-1']) for name in (
        'get_instances', 'get_security_groups', 'get_network_interfaces', 'get_network_acls', 'get_subnets')],
    (efs.EFSFacade, 'get_file_systems', [REGION]), (elasticache.ElastiCacheFacade, 'get_security_groups', [REGION]),
    (elasticache.ElastiCacheFacade, 'get_parameter_groups', [REGION]), (elb.ELBFacade, 'get_load_balancers', [REGION, 'vpc-1']),
    (elb.ELBFacade, 'get_policies', [REGION]), (elbv2.ELBv2Facade, 'get_load_balancers', [REGION, 'vpc-1']),
    (iam.IAMFacade, 'get_credential_reports', []), (kms.KMSFacade, 'get_keys', [REGION]),
    (redshift.RedshiftFacade, 'get_clusters', [REGION, 'vpc-1']),
    (redshift.RedshiftFacade, 'get_cluster_parameter_groups', [REGION]),
    (redshift.RedshiftFacade, 'get_cluster_security_groups', [REGION]), (route53.Route53Facade, 'get_domains', [REGION]),
    (route53.Route53Facade, 'get_hosted_zones', []), (route53.Route53Facade, 'get_resource_records', ['Z1']),
    (s3.S3Facade, 'get_buckets', []), (ses.SESFacade, 'get_identities', [REGION]), (sns.SNSFacade, 'get_topics', [REGION])]


def error(code):
    return ClientError({'Error': {'Code': code, 'Message': 'synthetic'}}, 'Operation')


class Client:
    """Every operation of this SDK client fails."""
    exceptions = SimpleNamespace(InvalidParameterValueException=type('InvalidParameterValue', (Exception,), {}))

    def __init__(self, code):
        self.code = code

    def __getattr__(self, name):
        return Mock(side_effect=error(self.code))


def failing(code, facade, method, arguments):
    """Call one listing of a facade while AWS answers every request with an error."""
    instance = facade(None, '111111111111') if facade is ec2.EC2Facade else facade(None)
    context = RunContext('aws').setup()
    try:
        with patch.object(AWSFacadeUtils, 'get_client', return_value=Client(code)), \
                patch('time.sleep'), patch('asyncio.sleep', AsyncMock()):
            result = context.loop.run_until_complete(getattr(instance, method)(*arguments))
        return result, list(context.collection_issues)
    finally:
        context.cleanup()


@pytest.mark.parametrize('code', ['ThrottlingException', 'ExpiredToken', 'AccessDenied'])
@pytest.mark.parametrize('facade,method,arguments', LISTINGS, ids=lambda value: getattr(value, '__name__', None) or str(value))
def test_failed_listing_is_a_recorded_gap(facade, method, arguments, code):
    result, issues = failing(code, facade, method, arguments)
    assert not result
    service = facade.__module__.rsplit('.', 1)[-1]
    # The paginator helper records the SDK's name, which the engine maps to ScoutSuite's.
    assert {AWSProvider.COLLECTION_SCOPE_ALIASES.get(issue['scope'], issue['scope']) for issue in issues} == {service}
    if code == 'AccessDenied' and service != 's3':  # S3 tries every Region and records one general failure.
        assert issues[0]['status'] == 'denied'


@pytest.mark.parametrize('facade,method', [
    (elasticache.ElastiCacheFacade, 'get_parameter_groups'), (redshift.RedshiftFacade, 'get_cluster_security_groups')])
def test_expected_answer_is_not_a_gap(facade, method):
    result, issues = failing('InvalidParameterValue', facade, method, [REGION])
    assert result == [] and not isinstance(result, IncompleteList) and issues == []


def test_no_facade_returns_an_empty_list_for_an_unrecorded_error():
    """Static gate for new facades: log-and-return-empty needs a recorded gap."""
    offenders = []
    for path in sorted(FACADES.glob('*.py')):
        source = path.read_text(encoding='utf-8')
        for handler in (node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.ExceptHandler)):
            text = ast.get_source_segment(source, handler)
            empties = any(
                isinstance(node, (ast.Return, ast.Assign)) and isinstance(node.value, ast.List) and not node.value.elts
                or isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'IncompleteList'
                for node in ast.walk(handler))
            # Config re-reads its recorders after a pagination error, which is already recorded.
            if path.name == 'config.py' and 'Unable to describe Config recorders' in text:
                continue
            if empties and 'print_exception' in text and not any(
                    recorded in text for recorded in ('record_', '_issue(', '_record(')):
                offenders.append(f'{path.name}:{handler.lineno}')
    assert offenders == []


@pytest.mark.parametrize('resources,service', [
    (Ec2Vpcs, 'ec2'), (ElastiCacheVpcs, 'elasticache'), (ELBVpcs, 'elb'), (ELBv2Vpcs, 'elbv2'), (RDSVpcs, 'rds'),
    (RedshiftVpcs, 'redshift'), (RegionalVpcs, 'vpc')])
def test_every_service_that_walks_vpcs_records_a_failed_vpc_list(resources, service):
    context = RunContext('aws').setup()
    try:
        facade = SimpleNamespace(partition='aws', ec2=SimpleNamespace(
            get_vpcs=AsyncMock(return_value=IncompleteList()), get_flow_logs=AsyncMock(return_value=[])))
        context.loop.run_until_complete(resources(facade, REGION).fetch_all())
        assert context.collection_issues == [{
            'status': 'partial', 'scope': service, 'reason_code': 'DescribeVpcsIncomplete', 'region': REGION}]
    finally:
        context.cleanup()


# --- From the gap to the finding ---

def assessed(service, rule, issue, region):
    """The assessment status of one clean rule when the run recorded this issue."""
    provider = SimpleNamespace(services={service: {'regions': {REGION: copy.deepcopy(region)}}}, service_list=[service],
                               COLLECTION_SCOPE_ALIASES=AWSProvider.COLLECTION_SCOPE_ALIASES)
    context = RunContext('aws').setup()
    try:
        if issue:
            context.record_collection_issue('denied', issue, 'AccessDenied')
        from ScoutSuite.bridge.rulesets import Ruleset
        ruleset = Ruleset('aws')
        ruleset.rules = [one for one in ruleset.rules if one.file == rule + '.json']
        run_rules(ruleset, provider)
    finally:
        context.cleanup()
    finding, *_ = provider.services[service]['findings'].values()
    return finding.get('assessment_status')


@pytest.mark.parametrize('service,rule,sdk_name,region', [
    ('awslambda', 'awslambda-function-env-secrets', 'lambda', {'functions': {}}),
    ('macie', 'macie-session-not-enabled', 'macie2', {'session_verified': True, 'session_status': 'ENABLED', 'not_enabled': False}),
    ('ec2', 'ec2-ebs-volume-not-encrypted', 'ec2', {'volumes': {}})])
def test_gap_under_the_sdk_name_reaches_the_rules_of_the_service(service, rule, sdk_name, region):
    assert rule + '.json' in DEFAULT
    assert assessed(service, rule, sdk_name, region) == 'incomplete'
    assert assessed(service, rule, 'sqs', region) != 'incomplete'
    assert assessed(service, rule, None, region) != 'incomplete'


@pytest.mark.parametrize('provider', ['aws', 'azure', 'gcp'])
def test_crashed_collector_is_a_gap_of_its_service(provider):
    from ScoutSuite.providers.base.resources.base import CompositeResources, Resources

    class Broken(Resources):
        region = REGION

        async def fetch_all(self):
            raise KeyError('synthetic')

    class Fine(Resources):
        async def fetch_all(self):
            self['one'] = {}

    class Service(CompositeResources):
        _children = [(Broken, 'broken'), (Fine, 'fine')]

        async def fetch_all(self, **kwargs):
            await self._fetch_children(self)

    class Services(BaseServicesConfig):
        def _is_provider(self, name):
            return False

    config = Services(None)
    config.demo, config.other = Service(None), Fine(None)
    context = RunContext(provider).setup()
    try:
        context.loop.run_until_complete(config.fetch(['demo', 'other'], [], []))
        assert config.demo['fine'] == {'one': {}} and config.demo['broken'] == {}
        assert context.collection_issues == [{
            'status': 'failed', 'scope': 'demo', 'reason_code': 'ResourceFetchFailed.broken', 'region': REGION}]
    finally:
        context.cleanup()
    assert current_service.get() is None, 'The service name does not leak out of its task'


# --- Conclusions from an unread list ---

def ec2_inventory(broken=()):
    """One VPC with one group, collected while some of the listings are denied."""
    pages = {
        'describe_instances': [], 'describe_network_interfaces': [],
        'describe_security_groups': [{'GroupName': 'demo', 'GroupId': 'sg-1', 'OwnerId': '1', 'Description': '',
                                      'IpPermissions': [], 'IpPermissionsEgress': []}]}

    async def get_all_pages(service, region, session, paginator, entity, **_):
        if paginator in broken:
            if broken[paginator] == 'raised':
                raise error('ThrottlingException')
            return IncompleteList()  # A denied listing, already recorded by the helper.
        return copy.deepcopy(pages[paginator])

    client = Mock()
    client.get_paginator.return_value.paginate.return_value = [{'Vpcs': [
        {'VpcId': 'vpc-1', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'State': 'available', 'OwnerId': '1'}]}]
    facade = SimpleNamespace(partition='aws', ec2=ec2.EC2Facade(None, '1'))
    context = RunContext('aws').setup()
    try:
        with patch.object(AWSFacadeUtils, 'get_all_pages', get_all_pages), \
                patch.object(AWSFacadeUtils, 'get_client', return_value=client):
            vpcs = Ec2Vpcs(facade, REGION)
            context.loop.run_until_complete(vpcs.fetch_all())
        return {'regions': {REGION: {'vpcs': dict(vpcs)}}}
    finally:
        context.cleanup()


@pytest.mark.parametrize('broken,flagged,incomplete', [
    ({}, 1, False), ({'describe_network_interfaces': 'denied'}, 0, True), ({'describe_network_interfaces': 'raised'}, 0, True),
    ({'describe_instances': 'denied'}, 1, False)])
def test_groups_are_not_unused_if_the_interfaces_were_not_read(broken, flagged, incomplete, tmp_path):
    finding, = evaluate('ec2-unused-security-group', {'ec2': ec2_inventory(broken)}, tmp_path).values()
    assert finding['flagged_items'] == flagged
    assert (finding.get('assessment_status') == 'incomplete') is incomplete


@pytest.mark.parametrize('broken,limited,issue,status', [
    ({}, False, None, 'complete'), ({'describe_instances': 'denied'}, False, None, 'failed'),
    ({'describe_instances': 'raised'}, False, None, 'failed'), ({}, True, None, 'regions_limited'),
    ({}, False, 'DescribeVpcsAccessDenied', 'failed'), ({}, False, 'DescribeImagesAccessDenied', 'complete'),
    ({}, None, None, None)])
def test_roles_are_not_without_instances_if_some_were_not_read(broken, limited, issue, status, tmp_path):
    services = role(assume({'Service': 'ec2.amazonaws.com'}))
    services['iam']['roles']['AROA1']['instance_profiles'] = {}
    services['ec2'] = ec2_inventory(broken)
    provider = SimpleNamespace(services=services, service_list=['ec2', 'iam'], _regions_limited=limited)
    provider._instance_inventory_status = lambda config: AWSProvider._instance_inventory_status(provider, config)
    context = RunContext('aws').setup()
    try:
        if issue:
            context.record_collection_issue('denied', 'ec2', issue, region=REGION)
        AWSProvider._match_instances_and_roles(provider)
    finally:
        context.cleanup()
    assert services['iam']['roles']['AROA1'].get('instances_inventory_status') == status
    finding, = evaluate('iam-ec2-role-without-instances', {'iam': services['iam']}, tmp_path).values()
    # An older saved report has no status: its finding stays visible, but is marked incomplete.
    assert finding['flagged_items'] == (status in ('complete', None))
    assert (finding.get('assessment_status') == 'incomplete') is (status != 'complete')


# --- Isolation between scans ---

@pytest.mark.parametrize('facade', [
    ec2.EC2Facade, elasticache.ElastiCacheFacade, elb.ELBFacade, elbv2.ELBv2Facade, redshift.RedshiftFacade, sns.SNSFacade])
def test_caches_belong_to_one_scan(facade):
    first, second = (facade(None, '1') if facade is ec2.EC2Facade else facade(None) for _ in range(2))
    caches = [name for name in vars(first) if 'cache' in name]
    assert caches and not [name for name in vars(facade) if name.endswith(('_cache', '_locks'))]
    assert all(getattr(first, name) is not getattr(second, name) for name in caches)


def test_second_account_does_not_inherit_flow_logs():
    async def flow_logs(account, pages):
        with patch.object(AWSFacadeUtils, 'get_all_pages', AsyncMock(return_value=pages)):
            return await ec2.EC2Facade(None, account).get_flow_logs(REGION)
    assert asyncio.run(flow_logs('1', [{'FlowLogId': 'fl-1'}])) == [{'FlowLogId': 'fl-1'}]
    assert asyncio.run(flow_logs('2', [])) == []
