"""Security groups as the collector delivers them, from answers described by hand."""
import pytest

from tests.contract.accounts.ec2_api import ANYWHERE, ANYWHERE_V6, INSIDE, in_vpc, permission, security_group
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.network_collection import collect, paged, vpc


def groups_of(*groups):
    """(security groups of the VPC, gaps)"""
    service, gaps, _ = collect('ec2', {'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1')]},
                                       'ec2:DescribeSecurityGroups': in_vpc('SecurityGroups', groups)})
    return service['regions'][REGION]['vpcs']['vpc-1']['security_groups'], gaps


def rules_of(*permissions):
    found, gaps = groups_of(security_group('sg-1', permissions))
    assert gaps == []
    return found['sg-1']['rules']['ingress']


def test_a_group():
    raw = {**security_group('sg-1', [permission('tcp', 443, source=ANYWHERE)], name='web'),
           'Tags': [{'Key': 'Stage', 'Value': 'test'}]}
    found, gaps = groups_of(raw, security_group('sg-2', []))
    expected = {'id': 'sg-1', 'name': 'web', 'arn': f'arn:aws:ec2:{REGION}:{ACCOUNT}:security-group/sg-1',
                'description': 'synthetic', 'owner_id': ACCOUNT, 'tags': {'Stage': 'test'}, 'is_default_configuration': False,
                'rules': {'ingress': {'protocols': {'TCP': {'ports': {'443': {'cidrs': [{'CIDR': ANYWHERE}]}}}}, 'count': 1},
                          'egress': {'protocols': {'ALL': {'ports': {'1-65535': {'cidrs': [{'CIDR': ANYWHERE}]}}}},
                                     'count': 1}}}
    assert gaps == [] and {name: found['sg-1'][name] for name in expected} == expected
    assert 'tags' not in found['sg-2'] and found['sg-2']['rules']['ingress'] == {'protocols': {}, 'count': 0}


@pytest.mark.parametrize('rule, protocol, ports', [
    (permission('tcp', 22), 'TCP', '22'), (permission('udp', 1000, 2000), 'UDP', '1000-2000'),
    (permission('tcp', 0, 65535), 'TCP', '0-65535'), (permission('-1'), 'ALL', '1-65535'),
    (permission('50'), '50', '1-65535'), (permission('icmpv6', -1), 'ICMPV6', '-1'),
    (permission('icmp', 8, -1), 'ICMP', 'Echo'), (permission('icmp', -1), 'ICMP', 'ALL'),
    (permission('icmp', 3, 4), 'ICMP', 'Destination Unreachable')])
def test_protocols_and_ports(rule, protocol, ports):
    """The first number of ICMP is the type of the message, not a port."""
    assert rules_of(rule) == {'protocols': {protocol: {'ports': {ports: {'cidrs': [{'CIDR': INSIDE}]}}}}, 'count': 1}


def test_grants_of_one_port_are_collected():
    pair = {'GroupId': 'sg-9', 'UserId': ACCOUNT, 'Description': 'peers'}
    first = {**permission('tcp', 443, source=ANYWHERE_V6), 'IpRanges': [{'CidrIp': INSIDE, 'Description': 'office'}],
             'UserIdGroupPairs': [pair],
             'PrefixListIds': [{'PrefixListId': 'pl-1', 'Description': 'edge'}, {'PrefixListId': 'pl-2'}]}
    found = rules_of(first, permission('tcp', 443, source=ANYWHERE), permission('tcp', 80))
    assert found == {'count': 5, 'protocols': {'TCP': {'ports': {
        '443': {'security_groups': [pair], 'cidrs': [{'CIDR': INSIDE}, {'CIDR': ANYWHERE_V6}, {'CIDR': ANYWHERE}],
                'prefix_lists': [{'PrefixListId': 'pl-1', 'Description': 'edge'},
                                 {'PrefixListId': 'pl-2', 'Description': None}]},
        '80': {'cidrs': [{'CIDR': INSIDE}]}}}}}


def test_a_permission_without_grants_keeps_its_port():
    empty = {**permission('tcp', 25), 'IpRanges': []}
    assert rules_of(empty) == {'protocols': {'TCP': {'ports': {'25': {}}}}, 'count': 0}


@pytest.mark.parametrize('incoming, outgoing, default', [
    ('sg-1', ANYWHERE, True), ('sg-2', ANYWHERE, False), ('sg-1', INSIDE, False), ('sg-1', ANYWHERE_V6, False)])
def test_the_configuration_that_aws_gives_a_default_group(incoming, outgoing, default):
    group = security_group('sg-1', [permission('-1', source=incoming)], outgoing=[permission('-1', source=outgoing)])
    found, _ = groups_of(group)
    assert found['sg-1']['is_default_configuration'] is default


def test_a_type_of_icmp_without_a_name():
    """The report has its number (X-50)."""
    found, gaps = groups_of(security_group('sg-1', []), security_group('sg-2', [permission('icmp', 255, -1)]),
                            security_group('sg-3', []))
    assert gaps == [] and list(found) == ['sg-1', 'sg-2', 'sg-3']
    assert list(found['sg-2']['rules']['ingress']['protocols']['ICMP']['ports']) == ['255']


def test_every_page_is_read():
    pages = paged('SecurityGroups', ('NextToken', 'NextToken'), [security_group('sg-1', [])], [security_group('sg-2', [])])
    service, gaps, _ = collect('ec2', {'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1')]}, 'ec2:DescribeSecurityGroups': pages})
    assert gaps == [] and list(service['regions'][REGION]['vpcs']['vpc-1']['security_groups']) == ['sg-1', 'sg-2']
