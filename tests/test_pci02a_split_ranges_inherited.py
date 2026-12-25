"""X-23: the inherited rules see that ranges together are the whole internet, such as 0.0.0.0/1 and 128.0.0.0/1.

Each case runs through the collector and the rule engine. The flagged paths name each range that is needed.
"""
import json

import pytest

from ScoutSuite.core import undetermined
from ScoutSuite.core.conditions import pass_condition
from tests.test_p6b_danger_rules import (
    ACCOUNT, FACADE, REGION, ClusterSecurityGroups, RDSSecurityGroups, SecurityGroups, evaluate, flagged, in_vpc, regional)
from tests.fixtures import ROOT

HALVES, HALVES_6 = ['0.0.0.0/1', '128.0.0.0/1'], ['::/1', '8000::/1']
# Ranges, and the positions of those that a rule names.
CASES = [
    (['0.0.0.0/0'], [0]), (['::/0'], [0]), (['0.0.0.0/0', '::/0'], [0, 1]), (['0.0.0.0/0', *HALVES], [0]),
    (HALVES, [0, 1]), (HALVES_6, [0, 1]), ([*HALVES, *HALVES_6], [0, 1, 2, 3]), ([*HALVES, '::/1'], [0, 1]),
    (['0.0.0.0/1', '128.0.0.0/2', '192.0.0.0/2'], [0, 1, 2]), (['10.0.0.0/8', *reversed(HALVES)], [1, 2]),
    (['malformed', *HALVES], [1, 2]),
    ([], []), (['0.0.0.0/1'], []), (['0.0.0.0/1', '128.0.0.0/2'], []), (['0.0.0.0/1', '8000::/1'], []),
    (['0.0.0.0/1', 'malformed'], []), (['10.0.0.0/8', '198.51.100.0/24'], []),
]
KNOWN_PORTS = {'MySQL': ('tcp', 3306), 'DNS': ('udp', 53), 'SSH': ('tcp', 22)}
EC2_RULES = [
    ('ec2-security-group-opens-all-ports-to-all', None, ('-1', None), 'ALL.ports.1-65535'),
    ('ec2-security-group-opens-all-ports-to-all', None, ('tcp', (0, 65535)), 'TCP.ports.0-65535'),
    ('ec2-security-group-opens-icmp-to-all', None, ('icmp', (-1, -1)), 'ICMP.ports.ALL'),
    ('ec2-security-group-opens-port-to-all', 'ec2-security-group-opens-TCP-port-to-all', ('tcp', (8080, 8080)),
     'TCP.ports.8080'),
    ('ec2-security-group-opens-port-to-all', 'ec2-security-group-opens-UDP-port-to-all', ('udp', (161, 161)),
     'UDP.ports.161'),
    *[('ec2-security-group-opens-known-port-to-all', f'ec2-security-group-opens-{name}-port-to-all', (protocol, (port, port)),
       f'{protocol.upper()}.ports.{port}') for name, (protocol, port) in KNOWN_PORTS.items()],
]
RULES = ROOT / 'ScoutSuite/providers/aws/rules/findings'
DATABASE_RULES = ['rds-security-group-allows-all', 'redshift-security-group-whitelists-all']


def permission(protocol, ports, cidrs):
    """A permission as in DescribeSecurityGroups, which lists IPv4 and IPv6 apart."""
    span = {} if ports is None else {'FromPort': ports[0], 'ToPort': ports[1]}
    return {'IpProtocol': protocol, **span, 'UserIdGroupPairs': [],
            'IpRanges': [{'CidrIp': cidr} for cidr in cidrs if ':' not in cidr],
            'Ipv6Ranges': [{'CidrIpv6': cidr} for cidr in cidrs if ':' in cidr]}


def ec2(*groups, egress=()):
    parser = SecurityGroups(FACADE, REGION, 'vpc-1')
    parsed = [parser._parse_security_group(
        {'GroupName': 'demo', 'GroupId': f'sg-{number}', 'OwnerId': ACCOUNT, 'Description': '',
         'IpPermissions': group, 'IpPermissionsEgress': list(egress)}) for number, group in enumerate(groups)]
    return {'ec2': in_vpc(security_groups=dict(parsed))}


def database(rule, *groups):
    listings = [[{'CIDRIP': cidr, 'Status': 'authorized'} for cidr in cidrs] for cidrs in groups]
    if rule.startswith('rds'):
        parsed = [RDSSecurityGroups(FACADE, REGION)._parse_security_group(
            {'DBSecurityGroupArn': f'arn:{number}', 'DBSecurityGroupName': f'group-{number}', 'IPRanges': ranges})
            for number, ranges in enumerate(listings)]
        return {'rds': regional(security_groups=dict(parsed))}
    parsed = [ClusterSecurityGroups(FACADE, REGION)._parse_security_group(
        {'ClusterSecurityGroupName': f'group-{number}', 'IPRanges': ranges}) for number, ranges in enumerate(listings)]
    return {'redshift': regional(security_groups=dict(parsed))}


@pytest.mark.parametrize('cidrs, positions', CASES, ids=str)
@pytest.mark.parametrize('case', EC2_RULES, ids=lambda case: f'{case[1] or case[0]}-{case[3]}')
def test_open_ports(case, cidrs, positions, tmp_path):
    rule, key, traffic, entry = case
    path = f'ec2.regions.{REGION}.vpcs.vpc-1.security_groups.sg-0.rules.ingress.protocols.{entry}.cidrs'
    found = flagged(evaluate(rule, ec2([permission(*traffic, cidrs)]), tmp_path))
    assert found == ({key or rule: [f'{path}.{position}.CIDR' for position in positions]} if positions else {})


@pytest.mark.parametrize('cidrs, positions', CASES, ids=str)
@pytest.mark.parametrize('rule', DATABASE_RULES)
def test_databases(rule, cidrs, positions, tmp_path):
    services = database(rule, cidrs)
    (group,) = services[rule.split('-')[0]]['regions'][REGION]['security_groups']
    path = f'{rule.split("-")[0]}.regions.{REGION}.security_groups.{group}.IPRanges'
    findings = evaluate(rule, services, tmp_path)
    assert findings[rule]['items'] == [f'{path}.{position}.CIDRIP' for position in positions]
    assert findings[rule]['checked_items'] == len(cidrs)


def test_ranges_of_two_permissions_for_one_port_add_up(tmp_path):
    rule = 'ec2-security-group-opens-port-to-all'
    both = [permission('tcp', (8080, 8080), [cidr]) for cidr in HALVES]
    assert len(flagged(evaluate(rule, ec2(both), tmp_path))['ec2-security-group-opens-TCP-port-to-all']) == 2


def test_ports_protocols_directions_and_groups_do_not_add_up(tmp_path):
    rule = 'ec2-security-group-opens-port-to-all'
    low = permission('tcp', (8080, 8080), HALVES[:1])
    others = [permission('tcp', (9090, 9090), HALVES[1:]), permission('udp', (8080, 8080), HALVES[1:])]
    high = permission('tcp', (8080, 8080), HALVES[1:])
    assert flagged(evaluate(rule, ec2([low, *others]), tmp_path)) == {}
    assert flagged(evaluate(rule, ec2([low], [high]), tmp_path)) == {}
    assert flagged(evaluate(rule, ec2([low], egress=[high]), tmp_path)) == {}
    assert flagged(evaluate(rule, ec2([], egress=[low, high]), tmp_path)) == {}


@pytest.mark.parametrize('rule', DATABASE_RULES)
def test_groups_of_databases_do_not_add_up(rule, tmp_path):
    assert flagged(evaluate(rule, database(rule, HALVES[:1], HALVES[1:]), tmp_path)) == {}


@pytest.mark.parametrize('rule', DATABASE_RULES)
def test_a_range_without_a_value_stays_undetermined(rule):
    services, service = database(rule, ['10.0.0.0/8', None]), rule.split('-')[0]
    (group,) = services[service]['regions'][REGION]['security_groups']
    conditions = json.loads((RULES / f'{rule}.json').read_text(encoding='utf-8'))['conditions']
    path = [service, 'regions', REGION, 'security_groups', group, 'IPRanges']
    assert [undetermined.evaluate(services, [*path, position, 'CIDRIP'], conditions) for position in '01'] == [False, None]
    # A ruleset may add conditions of its own to the list. They must keep narrowing the rule.
    assert undetermined.evaluate(services, [*path, '0', 'CIDRIP'], [*conditions, ['this', 'equal', '10.0.0.0/8']]) is False


@pytest.mark.parametrize('rule', sorted({case[0] for case in EC2_RULES} | set(DATABASE_RULES)))
def test_the_advice_fits_split_ranges(rule):
    """Whoever narrows only one half still lets half of the internet in."""
    advice = json.loads((RULES / f'{rule}.json').read_text(encoding='utf-8'))['remediation']
    assert '0.0.0.0/0' not in advice or ('every flagged range' in advice and all(cidr in advice for cidr in HALVES))


@pytest.mark.parametrize('field', ['CIDR', 'CIDRIP'])
def test_the_operator(field):
    ranges = [{field: cidr, 'Status': 'authorized'} for cidr in ['10.0.0.0/8', *HALVES]]
    answers = [pass_condition(ranges, 'openToEveryoneWith', cidr) for cidr in ['10.0.0.0/8', *HALVES, 'None']]
    assert answers == [False, True, True, False]
    assert pass_condition(ranges[:2], 'openToEveryoneWith', HALVES[0]) is False
    assert undetermined.decide(None, 'openToEveryoneWith', HALVES[0]) is None
