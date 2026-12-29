"""Steps that join parts of the network: names in rules, network ACLs, flow logs and peering connections."""
import json

import pytest

from tests.contract.adapter_current import ACCOUNT
from tests.contract.joined_services import (
    FAR, FAR_VPC, REGION, VPC, ec2, group, join, join_with_failure, network, place, regional)


def grants(*found, **more):
    """The grants in a rule of sg-1, after the services were joined."""
    one = group('sg-1')
    one['rules']['ingress']['protocols'] = {'TCP': {'ports': {'443': {'security_groups': list(found)}}}}
    services = join({'ec2': ec2([one, group('sg-2')])}, **more)
    ports = place(services, 'ec2', 'security_groups', 'sg-1', 'rules', 'ingress', 'protocols', 'TCP', 'ports')
    return [grant.get('GroupName', 'no name') for grant in ports['443']['security_groups']]


@pytest.mark.parametrize('grant,name', [
    ({'GroupId': 'sg-1', 'UserId': '222222222222'}, 'name of sg-1'), ({'GroupId': 'sg-2', 'UserId': ACCOUNT}, 'name of sg-2'),
    ({'GroupId': 'sg-2', 'UserId': ACCOUNT, 'VpcId': VPC}, 'name of sg-2'),
    ({'GroupId': 'sg-2', 'UserId': ACCOUNT, 'VpcId': 'vpc-unread'}, None), ({'GroupId': 'sg-gone', 'UserId': ACCOUNT}, None),
    ({'GroupId': 'sg-7', 'UserId': '222222222222', 'PeeringStatus': 'active'}, 'no name'),
    ({'GroupId': 'sg-7', 'UserId': '222222222222'}, 'no name'), ({'GroupId': 'sg-7'}, 'no name')])
def test_a_grant_to_a_group_of_the_account_shows_its_name(grant, name):
    assert grants(grant) == [name]


def test_networks_get_their_names(tmp_path):
    file = tmp_path / 'ranges.json'
    file.write_text(json.dumps({'prefixes': [{'ip_prefix': '192.0.2.0/24', 'name': ' Lab '}]}), encoding='utf-8')
    services = {'ec2': ec2([group('sg-1', {'443': ['192.0.2.7/32', '0.0.0.0/0']}, {'53': ['198.51.100.0/24']})])}
    found = place(join(services, ranges=(file, 'name')), 'ec2', 'security_groups', 'sg-1', 'rules')
    names = {side: [(grant['CIDR'], grant['CIDRName']) for port in found[side]['protocols']['TCP']['ports'].values()
                    for grant in port['cidrs']] for side in ('ingress', 'egress')}
    assert names == {'ingress': [('192.0.2.7/32', 'Lab'), ('0.0.0.0/0', 'All')],
                     'egress': [('198.51.100.0/24', 'Unknown CIDR')]}
    without = place(join(services), 'ec2', 'security_groups', 'sg-1', 'rules', 'egress', 'protocols', 'TCP', 'ports', '53')
    assert without == {'cidrs': [{'CIDR': '198.51.100.0/24'}]}


def entry(action='allow', cidr='0.0.0.0/0', ports='1-65535', protocol='ALL'):
    return {'RuleAction': action, 'CidrBlock': cidr, 'port_range': ports, 'protocol': protocol}


def verdicts(ingress, egress=None):
    """(first rule that opens everything, whether these are the rules of a new ACL), for traffic in and out."""
    acl = {'id': 'acl-1', 'Associations': [], 'rules': {'ingress': ingress, 'egress': egress or {}}}
    found = place(join({'vpc': network(acls={'acl-1': acl})}), 'vpc', 'network_acls', 'acl-1')
    return [(found[f'allow_all_{side}_traffic'], found[f'use_default_{side}_rules']) for side in ('ingress', 'egress')]


@pytest.mark.parametrize('ingress,expected', [
    ({}, (0, False)), ({'100': entry(), '32767': entry('deny')}, ('100', True)),
    ({'90': entry(), '32767': entry('deny')}, ('90', False)), ({'100': entry()}, ('100', False)),
    ({'100': entry(), '110': entry(), '32767': entry('deny')}, ('100', False)),
    ({'32767': entry('deny'), '100': entry()}, ('100', True)), ({'9': entry(), '10': entry('deny')}, ('9', False)),
    ({'100': entry('deny'), '200': entry()}, (0, False)), ({'100': entry(ports='443'), '200': entry()}, ('200', False)),
    ({'100': entry(protocol='TCP')}, (0, False)), ({'100': entry(cidr='10.0.0.0/8')}, (0, False)),
    ({'100': entry(cidr='::/0')}, ('100', False)),
    # A rule that denies a part does not close the rest, and one that denies everything does.
    ({'50': entry('deny', ports='23'), '100': entry(), '32767': entry('deny')}, ('100', False)),
    ({'50': entry('deny', cidr='198.51.100.0/24'), '100': entry()}, ('100', True)),
    ({'50': entry('deny', protocol='UDP'), '60': entry('deny', cidr='::/0'), '100': entry()}, ('100', False)),
    ({'50': entry('deny', ports='23'), '60': entry('deny'), '100': entry()}, (0, False))])
def test_an_acl_that_opens_everything_names_the_rule(ingress, expected):
    assert verdicts(ingress) == [expected, (0, False)]
    assert verdicts({}, ingress) == [(0, False), expected]


def test_the_default_acl_of_a_vpc_with_ipv6_has_two_rules_more():
    both = {'100': entry(), '101': entry(cidr='::/0'), '32767': entry('deny'), '32768': entry('deny', cidr='::/0')}
    assert verdicts(both, both) == [('100', True)] * 2
    for change in ({'101': entry(cidr='::/0', ports='443')}, {'101': entry('deny', cidr='::/0')}, {'200': entry(cidr='::/0')}):
        assert verdicts({**both, **change})[0] == ('100', False)


def test_a_subnet_names_its_acl():
    acl = {'id': 'acl-1', 'Associations': [{'SubnetId': 'subnet-1'}, {'SubnetId': 'subnet-2'}],
           'rules': {'ingress': {}, 'egress': {}}}
    subnets = place(join({'vpc': network(('subnet-1', 'subnet-2', 'subnet-3'), acls={'acl-1': acl})}), 'vpc', 'subnets')
    assert [subnet.get('network_acl') for subnet in subnets.values()] == ['acl-1', 'acl-1', None]


def test_an_acl_of_a_subnet_that_was_not_read_is_still_judged():
    acl = {'id': 'acl-1', 'Associations': [{'SubnetId': 'subnet-1'}, {'SubnetId': 'unread'}],
           'rules': {'ingress': {'100': entry()}, 'egress': {}}}
    services = join_with_failure({'vpc': network(acls={'acl-1': acl})})
    assert place(services, 'vpc', 'subnets', 'subnet-1', 'network_acl') == 'acl-1'
    assert place(services, 'vpc', 'network_acls', 'acl-1', 'allow_all_ingress_traffic') == '100'


def flow_logs(*resources):
    logs = {f'fl-{number}': {'id': f'fl-{number}', 'resource_id': resource} for number, resource in enumerate(resources)}
    return {'vpc': network(('subnet-1', 'subnet-2'), flow_logs=logs)}


@pytest.mark.parametrize('resources,vpc,subnets', [
    ((), None, [None, None]), ((VPC,), ['fl-0'], [['fl-0'], ['fl-0']]), (('subnet-2',), None, [None, ['fl-0']]),
    ((VPC, 'subnet-1'), ['fl-0'], [['fl-0', 'fl-1'], ['fl-0']]),
    (('vpc-deleted', 'eni-1', 'tgw-1'), None, [None, None])])
def test_a_vpc_and_its_subnets_name_their_flow_logs(resources, vpc, subnets):
    found = place(join(flow_logs(*resources)), 'vpc')
    assert found.get('flow_logs') == vpc
    assert [subnet.get('flow_logs') for subnet in found['subnets'].values()] == subnets


def test_a_flow_log_of_a_deleted_subnet_is_no_failure():
    assert place(join(flow_logs('subnet-deleted', 'subnet-1')), 'vpc', 'subnets', 'subnet-1', 'flow_logs') == ['fl-1']


def side(vpc, owner=ACCOUNT, region=REGION):
    return {'OwnerId': owner, 'VpcId': vpc, 'Region': region, 'PeeringOptions': {'AllowDnsResolutionFromRemoteVpc': False}}


def peered(accepter, requester):
    connection = {'id': 'pcx-1', 'AccepterVpcInfo': accepter, 'RequesterVpcInfo': requester}
    here, there = network(peering_connections={'pcx-1': connection}), network(region=FAR, vpc=FAR_VPC)
    return {'vpc': {'regions': {**here['regions'], **there['regions']}}}


@pytest.mark.parametrize('accepter,requester,peer,here,there', [
    (side(VPC), side('vpc-x', '222222222222'), ('vpc-x', '222222222222'), ['pcx-1'], None),
    (side('vpc-x', '222222222222'), side(VPC), ('vpc-x', '222222222222'), ['pcx-1'], None),
    (side(FAR_VPC, region=FAR), side(VPC), (VPC, ACCOUNT), None, ['pcx-1']),
    (side('vpc-y', region='eu-north-1'), side(VPC), (VPC, ACCOUNT), None, None)])
def test_a_peering_connection_shows_the_other_side(accepter, requester, peer, here, there):
    regions = join({'vpc': peered(accepter, requester)['vpc']})['vpc']['regions']
    connection = regions[REGION]['peering_connections']['pcx-1']
    assert (connection['peer_info']['VpcId'], connection['peer_info']['name']) == peer
    assert 'PeeringOptions' not in connection['peer_info'] and 'PeeringOptions' in connection['AccepterVpcInfo']
    assert regions[REGION]['vpcs'][VPC].get('peering_connections') == here
    assert regions[FAR]['vpcs'][FAR_VPC].get('peering_connections') == there


@pytest.mark.parametrize('accepter', [{}, {'VpcId': VPC}, side('unread')])
def test_a_peering_connection_with_an_unknown_side_has_no_peer(accepter):
    services = join_with_failure(peered(accepter, side(VPC, '222222222222')))
    assert 'peer_info' not in services['vpc']['regions'][REGION]['peering_connections']['pcx-1']


def test_a_region_without_vpcs_is_empty_and_no_failure():
    assert join({'vpc': regional(flow_logs={}, peering_connections={})})['vpc']['regions'] == {
        REGION: {'flow_logs': {}, 'peering_connections': {}}}
