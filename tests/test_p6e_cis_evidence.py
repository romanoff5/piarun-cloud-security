"""P6-E: CIS checks derived from several collected fields. Resources come from the real collectors."""
import asyncio
import copy
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from ScoutSuite.core.processingengine import ProcessingEngine
from ScoutSuite.core.ruleset import Ruleset
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.providers.aws.facade.ec2 import EC2Facade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList
from ScoutSuite.providers.aws.resources.accessanalyzer.analyzers import Analyzers
from ScoutSuite.providers.aws.resources.cis_evidence import annotate_cis_evidence
from ScoutSuite.providers.aws.resources.cloudtrail.trails import Trails
from ScoutSuite.providers.aws.resources.ec2.securitygroups import SecurityGroups
from ScoutSuite.providers.aws.resources.iam.policies import Policies
from ScoutSuite.providers.aws.resources.s3.buckets import Buckets
from ScoutSuite.providers.aws.resources.vpc.flow_logs import FlowLogs
from ScoutSuite.providers.aws.resources.vpc.network_acls import NetworkACLs
from ScoutSuite.providers.aws.resources.vpc.peering_connections import PeeringConnections
from ScoutSuite.providers.aws.resources.vpc.vpcs import RegionalVpcs
from tests.test_p6b_danger_rules import ACCOUNT, DEFAULT, FACADE, OTHER, REGION, ROOT, in_vpc, regional

PROFILE = ROOT / 'ScoutSuite/providers/aws/rules/rulesets/cis-foundations-7.1.0-partial.json'
RULES = {**DEFAULT, **json.loads(PROFILE.read_text(encoding='utf-8'))['rules']}


def assess(rule, services, tmp_path):
    """Annotate and evaluate one rule. Returns 'insecure', 'secure', 'unknown' or 'none', and the items."""
    path = tmp_path / 'ruleset.json'
    path.write_text(json.dumps({'about': 'offline', 'rules': {rule + '.json': RULES[rule + '.json'][-1:]}}))
    provider = SimpleNamespace(services=copy.deepcopy(services), service_list=list(services))
    annotate_cis_evidence(provider.services, provider.service_list, ACCOUNT)
    once = copy.deepcopy(provider.services)
    annotate_cis_evidence(provider.services, provider.service_list, ACCOUNT)
    assert provider.services == once, 'A saved report can be evaluated again'
    context = RunContext('aws').setup()
    try:
        ProcessingEngine(Ruleset(cloud_provider='aws', filename=str(path), account_id=ACCOUNT)).run(provider)
        assert not context.errors
    finally:
        context.cleanup()
    finding, = provider.services[rule.split('-')[0]]['findings'].values()
    counts = finding['evaluation_summary']['counts']
    assert sum(bool(count) for count in counts.values()) <= 1
    return next((outcome for outcome, count in counts.items() if count), 'none'), finding['items']


# --- Security groups ---

def group(*rules):
    raw = [{'IpProtocol': protocol, 'UserIdGroupPairs': [], 'IpRanges': [], 'Ipv6Ranges': [],
            **({} if ports is None else {'FromPort': ports[0], 'ToPort': ports[1]}),
            **sources} for protocol, ports, sources in rules]
    name, item = SecurityGroups(FACADE, REGION, 'vpc-1')._parse_security_group(
        {'GroupName': 'demo', 'GroupId': 'sg-1', 'OwnerId': ACCOUNT, 'Description': '', 'IpPermissions': raw,
         'IpPermissionsEgress': []})
    return {'ec2': in_vpc(security_groups={name: item})}


def v4(*cidrs):
    return {'IpRanges': [{'CidrIp': cidr} for cidr in cidrs]}


def v6(*cidrs):
    return {'Ipv6Ranges': [{'CidrIpv6': cidr} for cidr in cidrs]}


LIST = {'PrefixListIds': [{'PrefixListId': 'pl-1'}]}


@pytest.mark.parametrize('rules,ipv4,ipv6', [
    ([('tcp', (22, 22), v4('0.0.0.0/0'))], 'insecure', 'secure'),
    ([('tcp', (22, 22), v6('::/0'))], 'secure', 'insecure'),
    ([('tcp', (20, 25), v4('0.0.0.0/0'))], 'insecure', 'secure'),
    ([('udp', (3389, 3389), v4('0.0.0.0/0'))], 'insecure', 'secure'),
    ([('udp', (22, 22), v4('0.0.0.0/0'))], 'secure', 'secure'),
    ([('-1', None, {**v4('0.0.0.0/0'), **v6('::/0')})], 'insecure', 'insecure'),
    ([('tcp', (22, 22), v4('0.0.0.0/1')), ('tcp', (0, 100), v4('128.0.0.0/1'))], 'insecure', 'secure'),
    ([('tcp', (22, 22), v4('0.0.0.0/1', '10.0.0.0/8'))], 'secure', 'secure'),
    ([('tcp', (443, 443), {**v4('0.0.0.0/0'), **LIST})], 'secure', 'secure'),
    ([('icmp', (8, 0), v4('0.0.0.0/0'))], 'secure', 'secure'),
    ([], 'secure', 'secure'),
    ([('tcp', (22, 22), LIST)], 'unknown', 'unknown'),
])
def test_remote_admin_ports(rules, ipv4, ipv6, tmp_path):
    services = group(*rules)
    for version, expected in ((4, ipv4), (6, ipv6)):
        outcome, items = assess(f'ec2-security-group-opens-remote-admin-ipv{version}', services, tmp_path)
        assert outcome == expected
        assert items == ([f'ec2.regions.{REGION}.vpcs.vpc-1.security_groups.sg-1'] if expected == 'insecure' else [])


@pytest.mark.parametrize('ports,source,expected', [
    ((445, 445), v4('0.0.0.0/0'), 'insecure'), ((400, 500), v6('::/0'), 'insecure'),
    ((445, 445), v4('10.0.0.0/8'), 'secure'), ((445, 445), LIST, 'unknown')])
def test_cifs(ports, source, expected, tmp_path):
    assert assess('ec2-security-group-opens-cifs-to-all', group(('tcp', ports, source)), tmp_path)[0] == expected


# --- Network ACLs ---

def acl(*entries):
    raw = [{'RuleNumber': number, 'RuleAction': action, 'Egress': False, 'Protocol': protocol,
            ('Ipv6CidrBlock' if ':' in cidr else 'CidrBlock'): cidr,
            **({} if ports is None else {'PortRange': {'From': ports[0], 'To': ports[1]}})}
           for number, action, protocol, ports, cidr in entries]
    name, item = NetworkACLs(FACADE, REGION, 'vpc-1')._parse_network_acl(
        {'NetworkAclId': 'acl-1', 'IsDefault': False, 'Associations': [], 'Entries': raw[::-1]})
    return {'vpc': in_vpc(network_acls={name: item})}


ALLOW = (100, 'allow', '-1', None, '0.0.0.0/0')
SSH, RDP = (22, 22), (3389, 3389)


@pytest.mark.parametrize('entries,expected', [
    ([ALLOW], 'insecure'),
    ([(9, 'deny', '6', SSH, '0.0.0.0/0'), ALLOW], 'insecure'),  # RDP is still open.
    ([(8, 'deny', '6', SSH, '0.0.0.0/0'), (9, 'deny', '6', RDP, '0.0.0.0/0'), (10, 'deny', '17', RDP, '0.0.0.0/0'), ALLOW],
     'secure'),
    ([(200, 'deny', '6', SSH, '0.0.0.0/0'), (201, 'deny', '-1', None, '0.0.0.0/0'), ALLOW], 'insecure'),
    ([(9, 'deny', '6', SSH, '10.0.0.0/8'), (100, 'allow', '6', SSH, '0.0.0.0/0')], 'insecure'),
    ([(100, 'allow', '6', (20, 30), '::/0')], 'insecure'),
    ([(100, 'allow', '6', SSH, '0.0.0.0/1'), (101, 'allow', '6', SSH, '128.0.0.0/1')], 'insecure'),
    ([(100, 'allow', '6', (443, 443), '0.0.0.0/0'), (101, 'allow', '6', SSH, '10.0.0.0/8')], 'secure'),
])
def test_network_acl(entries, expected, tmp_path):
    outcome, items = assess('vpc-network-acl-opens-remote-admin-ports', acl(*entries), tmp_path)
    assert (outcome, len(items)) == (expected, expected == 'insecure')


# --- Flow logs ---

def vpc(logs=(), failed=False, owner=ACCOUNT):
    raw = {'VpcId': 'vpc-1', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'State': 'available', 'OwnerId': owner}
    subnet = {'SubnetId': 'subnet-1', 'SubnetArn': 'arn:subnet', 'Ipv6CidrBlockAssociationSet': []}
    ec2 = SimpleNamespace(
        get_vpcs=AsyncMock(return_value=[raw]), get_subnets=AsyncMock(return_value=[subnet]),
        get_network_acls=AsyncMock(return_value=[]),
        get_flow_logs=AsyncMock(return_value=IncompleteList() if failed else [
            {'FlowLogId': f'fl-{number}', 'FlowLogStatus': 'ACTIVE', 'DeliverLogsStatus': 'SUCCESS', 'ResourceId': 'vpc-1',
             'TrafficType': 'ALL', **log} for number, log in enumerate(logs)]))
    facade = SimpleNamespace(partition='aws', ec2=ec2)
    vpcs, flow_logs = RegionalVpcs(facade, REGION), FlowLogs(facade, REGION)

    async def collect():
        await vpcs.fetch_all()
        await flow_logs.fetch_all()
    asyncio.run(collect())
    return {'vpc': regional(vpcs=dict(vpcs), flow_logs=dict(flow_logs))}


@pytest.mark.parametrize('options,expected', [
    ({}, 'insecure'),
    ({'logs': [{}]}, 'secure'),
    ({'logs': [{'TrafficType': 'REJECT'}]}, 'secure'),
    ({'logs': [{'TrafficType': 'ACCEPT'}]}, 'insecure'),
    ({'logs': [{'DeliverLogsStatus': 'FAILED'}]}, 'insecure'),
    ({'logs': [{'DeliverLogsStatus': 'FAILED'}, {}]}, 'secure'),
    ({'logs': [{'ResourceId': 'subnet-1'}]}, 'secure'),
    ({'logs': [{'ResourceId': 'vpc-2'}]}, 'insecure'),
    ({'failed': True}, 'unknown'),
    ({'owner': OTHER}, 'unknown'),
])
def test_vpc_flow_log(options, expected, tmp_path):
    assert assess('vpc-without-active-flow-log', vpc(**options), tmp_path)[0] == expected


# --- S3 object-level logging ---

def bucket(region=REGION):
    raw = {'Name': 'data', 'CreationDate': '2026-01-01', 'region': region}
    buckets = Buckets(SimpleNamespace(session=None, s3=SimpleNamespace(get_buckets=AsyncMock(return_value=[raw]))))
    with patch('ScoutSuite.providers.aws.resources.s3.buckets.get_partition_name', return_value='aws'):
        asyncio.run(buckets.fetch_all())
    return {'buckets': dict(buckets)}


def trails(*raw, region=REGION, status='complete'):
    items = {}
    for number, changes in enumerate(raw):
        key, item = Trails(FACADE, region)._parse_trail({
            'Name': f't{number}', 'TrailARN': f'arn:trail/{number}', 'HomeRegion': REGION, 'S3BucketName': 'logs',
            'IsLogging': True, 'IncludeGlobalServiceEvents': True, 'IsMultiRegionTrail': True,
            'selector_collection_status': 'success', **changes})
        items[key] = item
    return {region: {'trails': items, 'trails_inventory_status': status}}


def basic(*values, mode='All'):
    return {'EventSelectors': [{'ReadWriteType': mode, 'DataResources': [{'Type': 'AWS::S3::Object', 'Values': list(values)}]}]}


def advanced(**fields):
    rows = [{'Field': 'eventCategory', 'Equals': ['Data']}, {'Field': 'resources.type', 'Equals': ['AWS::S3::Object']}]
    return {'AdvancedEventSelectors': [{'FieldSelectors': rows + [
        {'Field': name.replace('_', '.'), **value} for name, value in fields.items()]}]}


ALL, ONE = 'arn:aws:s3', 'arn:aws:s3:::data/'


@pytest.mark.parametrize('trail,write,read', [
    (None, 'insecure', 'insecure'),
    ({}, 'insecure', 'insecure'),
    (basic(ALL), 'secure', 'secure'),
    (basic(ALL + ':::'), 'secure', 'secure'),
    (basic(ONE, mode='WriteOnly'), 'secure', 'insecure'),
    (basic(ALL, mode='ReadOnly'), 'insecure', 'secure'),
    (basic(ONE + 'logs/'), 'insecure', 'insecure'),
    (basic('arn:aws:s3:::data-2/'), 'insecure', 'insecure'),
    ({**basic(ALL), 'IsLogging': False}, 'insecure', 'insecure'),
    ({**basic(ALL), 'IsLogging': None}, 'unknown', 'unknown'),
    ({'selector_collection_status': 'failed'}, 'unknown', 'unknown'),
    (advanced(), 'secure', 'secure'),
    (advanced(readOnly={'Equals': ['false']}), 'secure', 'insecure'),
    (advanced(resources_ARN={'StartsWith': [ONE]}), 'secure', 'secure'),
    (advanced(resources_ARN={'StartsWith': [ONE + 'x']}), 'insecure', 'insecure'),
    (advanced(resources_ARN={'NotStartsWith': [ONE]}), 'insecure', 'insecure'),
    (advanced(resources_ARN={'NotStartsWith': ['arn:aws:s3:::logs/']}), 'secure', 'secure'),
    (advanced(eventName={'Equals': ['PutObject']}), 'insecure', 'insecure'),
])
def test_object_logging(trail, write, read, tmp_path):
    services = {'s3': bucket(), 'cloudtrail': {'regions': trails(*[trail] if trail is not None else [])}}
    for kind, expected in (('write', write), ('read', read)):
        assert assess(f's3-bucket-object-{kind}-logging-disabled', services, tmp_path)[0] == expected


def test_object_logging_across_regions(tmp_path):
    rule = 's3-bucket-object-write-logging-disabled'
    away = trails(basic(ALL), region='us-east-1')
    s3 = bucket('us-east-1')
    # The bucket's Region lists a stub; the selectors are stored with the trail's home Region.
    assert assess(rule, {'s3': s3, 'cloudtrail': {'regions': {**away, **trails(basic(ALL))}}}, tmp_path)[0] == 'secure'
    assert assess(rule, {'s3': s3, 'cloudtrail': {'regions': away}}, tmp_path)[0] == 'unknown'
    # A trail of another Region that does not cover this one is not listed, and does not help.
    single = trails({**basic(ALL), 'IsMultiRegionTrail': False})
    assert assess(rule, {'s3': s3, 'cloudtrail': {'regions': {**trails(region='us-east-1'), **single}}}, tmp_path)[0] == 'insecure'


@pytest.mark.parametrize('services', [
    {'s3': bucket()}, {'s3': bucket(), 'cloudtrail': {'regions': {}}},
    {'s3': bucket(), 'cloudtrail': {'regions': trails(status='failed')}}])
def test_object_logging_without_trail_evidence(services, tmp_path):
    assert assess('s3-bucket-object-read-logging-disabled', services, tmp_path) == ('unknown', [])


# --- Identity ---

def iam(attached=(), complete=True):
    _, policy = Policies(FACADE)._parse_policy({
        'PolicyId': 'P1', 'PolicyName': 'AWSSupportAccess', 'Arn': 'arn:aws:iam::aws:policy/AWSSupportAccess',
        'PolicyDocument': {}, 'attached_to': {'roles': [{'name': name, 'id': name} for name in attached]}})
    return {'iam': {'policies': {'P1': policy} if attached else {}, 'identity_inventory': {
        'components': {'policies': 'complete' if complete else 'partial'}}}}


@pytest.mark.parametrize('services,expected', [
    (iam(), 'insecure'), (iam(['support']), 'secure'), (iam(['support'], complete=False), 'secure'),
    (iam(complete=False), 'unknown'), ({'iam': {}}, 'none')])
def test_support_role(services, expected, tmp_path):
    outcome, items = assess('iam-no-support-role', services, tmp_path)
    assert (outcome, items) == (expected, ['iam.support_access.support'] if expected == 'insecure' else [])


@pytest.mark.parametrize('policies,complete,expected', [
    (['P1'], True, 'insecure'), (None, True, 'secure'), (None, False, 'unknown')])
def test_user_with_managed_policies(policies, complete, expected, tmp_path):
    services = iam(complete=complete)
    services['iam']['users'] = {'U1': {'id': 'U1', 'name': 'demo', **({'policies': policies} if policies else {})}}
    assert assess('iam-user-with-policies', services, tmp_path)[0] == expected


def analyzers(*kinds, census='complete', status='ACTIVE'):
    rows = dict(Analyzers(FACADE, REGION)._parse_analyzer(
        {'arn': f'arn:aws:access-analyzer:{REGION}:{ACCOUNT}:analyzer/{kind}', 'type': kind, 'status': status})
        for kind in kinds)
    # AccessAnalyzer.fetch_all sets these two fields for the Region.
    return {'accessanalyzer': regional(analyzers=rows, analyzer_census_status=census,
                                       analyzer_not_configured=census == 'complete' and not rows)}


@pytest.mark.parametrize('services,expected', [
    (analyzers(), 'not_applicable'), (analyzers('ACCOUNT'), 'secure'), (analyzers('ORGANIZATION'), 'secure'),
    (analyzers('ACCOUNT_UNUSED_ACCESS'), 'insecure'), (analyzers('ACCOUNT', status='DISABLED'), 'insecure'),
    (analyzers('ACCOUNT_UNUSED_ACCESS', 'ACCOUNT'), 'secure'), (analyzers(census='incomplete'), 'unknown')])
def test_external_access_analyzer(services, expected, tmp_path):
    assert assess('accessanalyzer-no-external-access-analyzer', services, tmp_path)[0] == expected


@pytest.mark.parametrize('service', ['ec2', 'vpc', 's3', 'accessanalyzer'])
def test_empty_inventory(service, tmp_path):
    rules = {'ec2': 'ec2-security-group-opens-cifs-to-all', 'vpc': 'vpc-without-active-flow-log',
             's3': 's3-bucket-object-read-logging-disabled', 'accessanalyzer': 'accessanalyzer-no-external-access-analyzer'}
    assert assess(rules[service], {service: {'regions': {}}}, tmp_path) == ('none', [])


# --- Peering routes ---

def peering(*routes, vpc='vpc-1', accepter=True, failed=False, connections=1):
    peer = {'VpcId': 'vpc-2', 'OwnerId': OTHER, 'CidrBlock': '10.2.0.0/16',
            'CidrBlockSet': [{'CidrBlock': '10.2.0.0/16'}, {'CidrBlock': '10.3.0.0/24'}],
            'Ipv6CidrBlockSet': [{'Ipv6CidrBlock': '2001:db8:2::/56'}]} if accepter else {'VpcId': 'vpc-2'}
    ec2 = SimpleNamespace(
        get_peering_connections=AsyncMock(return_value=[{
            'VpcPeeringConnectionId': 'pcx-1', 'RequesterVpcInfo': {'VpcId': 'vpc-1', 'CidrBlock': '10.1.0.0/16'},
            'AccepterVpcInfo': peer}][:connections]),
        get_route_tables=AsyncMock(return_value=IncompleteList() if failed else [
            {'RouteTableId': 'rtb-1', 'VpcId': vpc, 'Routes': [
                {'DestinationCidrBlock': '10.1.0.0/16', 'GatewayId': 'local'},
                *[{'VpcPeeringConnectionId': 'pcx-1', 'State': 'active', **route} for route in routes]]}]))
    resources = PeeringConnections(SimpleNamespace(partition='aws', ec2=ec2), REGION)
    asyncio.run(resources.fetch_all())
    assert ec2.get_route_tables.await_count == connections, 'Route tables are only read when they matter'
    return {'vpc': regional(peering_connections=dict(resources))}


def route(cidr):
    return {'DestinationIpv6CidrBlock' if ':' in cidr else 'DestinationCidrBlock': cidr}


@pytest.mark.parametrize('services,expected', [
    (peering(route('10.2.0.0/16')), 'insecure'),
    (peering(route('10.0.0.0/8')), 'insecure'),
    (peering(route('10.3.0.0/24')), 'insecure'),
    (peering(route('2001:db8:2::/56')), 'insecure'),
    (peering(route('10.2.1.0/24'), route('10.2.0.0/16')), 'insecure'),
    (peering(route('10.1.0.0/16'), vpc='vpc-2'), 'insecure'),
    (peering(route('10.2.1.0/24')), 'secure'),
    (peering(), 'secure'),
    (peering({**route('10.2.0.0/16'), 'State': 'blackhole'}), 'secure'),
    (peering({**route('10.2.0.0/16'), 'VpcPeeringConnectionId': 'pcx-2'}), 'secure'),
    (peering({'DestinationPrefixListId': 'pl-1'}), 'unknown'),
    (peering(route('10.2.0.0/16'), accepter=False), 'unknown'),
    (peering(failed=True), 'unknown'),
    (peering(connections=0), 'none'),
])
def test_peering_routes(services, expected, tmp_path):
    outcome, items = assess('vpc-routing-tables-with-peering', services, tmp_path)
    assert (outcome, len(items)) == (expected, expected == 'insecure')


def test_peering_routes_name_the_route_table():
    connection, = peering(route('10.2.0.0/16'))['vpc']['regions'][REGION]['peering_connections'].values()
    assert connection['peering_routes'] == [
        {'route_table_id': 'rtb-1', 'vpc_id': 'vpc-1', 'destination': '10.2.0.0/16', 'scope': 'whole_vpc'}]


@pytest.mark.parametrize('method', ['get_peering_connections', 'get_route_tables'])
def test_failed_vpc_listing_is_recorded(method):
    context = RunContext('aws').setup()
    try:
        with patch.object(AWSFacadeUtils, 'get_all_pages', AsyncMock(side_effect=RuntimeError('synthetic'))):
            result = context.loop.run_until_complete(getattr(EC2Facade(None, ACCOUNT), method)(REGION))
        assert isinstance(result, IncompleteList)
        issue, = context.collection_issues
        assert (issue['scope'], issue['region']) == ('vpc', REGION)
    finally:
        context.cleanup()


def annotated(services):
    annotate_cis_evidence(services, list(services), ACCOUNT)
    return services


# The rules that the default ruleset enables also go through the evidence contract in test_p6b_rule_evidence.py.
CASES = {
    'vpc-routing-tables-with-peering': (peering(route('10.2.0.0/16')), [peering(route('10.2.1.0/24'))], 1),
    'accessanalyzer-no-external-access-analyzer': (
        annotated(analyzers('ACCOUNT_UNUSED_ACCESS')), [annotated(analyzers('ACCOUNT'))], 1),
    'ec2-security-group-opens-cifs-to-all': (
        annotated(group(('tcp', (445, 445), v4('0.0.0.0/0')))), [annotated(group(('tcp', (445, 445), v4('10.0.0.0/8'))))], 1),
    'iam-no-support-role': (annotated(iam()), [annotated(iam(['support']))], 1),
}
