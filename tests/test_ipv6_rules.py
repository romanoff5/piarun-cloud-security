"""Rules about what everyone may send, for IPv6 as for IPv4 (X-06, X-79)."""
import pytest

from piarun.providers.aws.resources.ec2.security_group_rules import rules_of
from tests.contract.joined_services import ec2, group, join, join_with_failure, network
from tests.test_p6b_danger_rules import evaluate

ICMP = 'ec2-security-group-opens-icmp-to-all'
V4, V6 = '0.0.0.0/0', '::/0'
ACL_RULES = ('vpc-custom-network-acls-allow-all', 'vpc-default-network-acls-allow-all', 'vpc-subnet-with-bad-acls')


def permission(protocol, *networks, first=-1, last=-1):
    """As DescribeSecurityGroups answers."""
    return {'IpProtocol': protocol, 'FromPort': first, 'ToPort': last, 'UserIdGroupPairs': [], 'PrefixListIds': [],
            'IpRanges': [{'CidrIp': network} for network in networks if ':' not in network],
            'Ipv6Ranges': [{'CidrIpv6': network} for network in networks if ':' in network]}


def icmp_finding(tmp_path, incoming, outgoing=()):
    one = {**group('sg-1'), 'rules': {'ingress': rules_of(incoming), 'egress': rules_of(outgoing)}}
    finding, = evaluate(ICMP, {'ec2': ec2([one])}, tmp_path).values()
    return finding


@pytest.mark.parametrize('incoming,flagged', [
    ([permission('icmpv6', V6)], 1), ([permission('58', V6)], 1), ([permission('icmpv6', V6, first=128, last=0)], 1),
    ([permission('icmpv6', '::/1', '8000::/1')], 2), ([permission('icmp', V4)], 1),
    ([permission('icmp', V4), permission('icmpv6', V6)], 2),
    # ICMP for IPv6 cannot arrive from an IPv4 address, and a private network is not everyone.
    ([permission('icmpv6', V4)], 0), ([permission('icmpv6', 'fd00::/8')], 0), ([permission('icmp', '10.0.0.0/8')], 0),
    ([permission('tcp', V6, first=443, last=443)], 0), ([], 0)])
def test_icmp_from_everyone(incoming, flagged, tmp_path):
    finding = icmp_finding(tmp_path, incoming)
    assert finding['flagged_items'] == flagged and finding.get('assessment_status') != 'incomplete'


def test_icmp_to_everyone_is_no_finding(tmp_path):
    assert icmp_finding(tmp_path, [], [permission('icmpv6', V6)])['flagged_items'] == 0


def entry(action, cidr, ports='1-65535', protocol='ALL'):
    return {'RuleAction': action, 'CidrBlock': cidr, 'port_range': ports, 'protocol': protocol}


def with_acl(ingress, egress=None):
    acl = {'id': 'acl-1', 'IsDefault': False, 'Associations': [{'SubnetId': 'subnet-1'}],
           'rules': {'ingress': ingress, 'egress': egress or {}}}
    return {'vpc': network(('subnet-1', 'subnet-2'), acls={'acl-1': acl})}


def acl_findings(services, tmp_path):
    """{rule ID: number of flagged items} without those that flag nothing"""
    found = {key: finding for rule in ACL_RULES for key, finding in evaluate(rule, services, tmp_path).items()}
    return {key: finding['flagged_items'] for key, finding in found.items() if finding['flagged_items']}


CUSTOM, SUBNET = 'vpc-custom-network-acls-allow-all-', 'vpc-subnet-with-allow-all-{}-acls'


# If both are open, the rule for IPv4 is named, because saved exceptions name it.
@pytest.mark.parametrize('rules,number,ipv6', [
    ({'100': entry('allow', V6)}, '100', '100'), ({'100': entry('allow', V6), '32768': entry('deny', V6)}, '100', '100'),
    ({'90': entry('allow', V6), '100': entry('allow', V4), '32767': entry('deny', V4)}, '100', '90'),
    ({'50': entry('deny', V4), '100': entry('allow', V6)}, '100', '100'),
    ({'50': entry('deny', V6), '100': entry('allow', V4), '110': entry('allow', V4)}, '100', 0),
    ({'50': entry('deny', V6, '22-22', 'TCP'), '100': entry('allow', V6)}, '100', '100'),
    ({'9': entry('allow', V6), '10': entry('deny', V6)}, '9', '9')])
@pytest.mark.parametrize('side', ['ingress', 'egress'])
def test_an_acl_that_opens_one_family_is_open(rules, number, ipv6, side, tmp_path):
    services = join(with_acl(rules) if side == 'ingress' else with_acl({}, rules))
    acl = services['vpc']['regions']['eu-west-1']['vpcs']['vpc-1']['network_acls']['acl-1']
    assert (acl[f'allow_all_{side}_traffic'], acl[f'allow_all_{side}_ipv6_traffic']) == (number, ipv6)
    assert acl_findings(services, tmp_path) == {CUSTOM + side: 1, SUBNET.format(side): 1}


@pytest.mark.parametrize('rules', [
    {}, {'100': entry('allow', '2001:db8::/32')}, {'100': entry('allow', V6, '443-443')}, {'100': entry('allow', V6, protocol='TCP')},
    {'50': entry('deny', V6), '100': entry('allow', V6)}, {'9': entry('deny', V6), '10': entry('allow', V6)}])
def test_a_closed_acl_is_closed_for_ipv6(rules, tmp_path):
    assert acl_findings(join(with_acl(rules, rules)), tmp_path) == {}


def test_a_rule_without_a_network_is_unknown(tmp_path):
    services = join_with_failure(with_acl({'100': entry('allow', None)}))
    finding = evaluate(ACL_RULES[0], services, tmp_path)[CUSTOM + 'ingress']
    assert finding['assessment_status'] == 'incomplete'
