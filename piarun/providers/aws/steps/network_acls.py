"""The subnets of network ACLs, and whether an ACL lets everything through."""
from functools import partial

from piarun.providers.aws.steps.security_groups import SIDES
from piarun.providers.aws.steps.walk import EMPTY, join_each, reported

EVERYTHING = {'port_range': '1-65535', 'protocol': 'ALL'}
IPV4, IPV6 = '0.0.0.0/0', '::/0'


def join_network_acls(data):
    join_each('The network ACL', data.services['vpc'], 'regions.*.vpcs.*.network_acls.*',
              partial(_join_acl, data), fails=EMPTY)


def _join_acl(data, keys, acl):
    region, vpc, key = keys
    with reported(f'The subnets of the network ACL {key} in {region}'):
        subnets = data.services['vpc']['regions'][region]['vpcs'][vpc]
        for association in acl['Associations']:
            subnets['subnets'][association['SubnetId']]['network_acl'] = key
    with reported(f'The rules of the network ACL {key} in {region}'):
        for side in SIDES:
            rules = acl['rules'][side]
            numbers = {network: _rule_for_everything(rules, network) for network in (IPV4, IPV6)}
            # One rule is named, as before the check knew IPv6. That of IPv4 comes first, so that saved exceptions still fit.
            acl[f'allow_all_{side}_traffic'] = numbers[IPV4] or numbers[IPV6]
            acl[f'allow_all_{side}_ipv6_traffic'] = numbers[IPV6]
            acl[f'use_default_{side}_rules'] = int(numbers[IPV4]) == 100 and (len(rules) == 2 or _is_default(rules, numbers[IPV6]))


def _is_default(rules, number_for_ipv6):
    """Whether these are the rules that AWS gives the default ACL of a VPC with IPv6: allow and deny for each family (X-81)."""
    return set(map(int, rules)) == {100, 101, 32767, 32768} and int(number_for_ipv6) == 101


def _rule_for_everything(rules, network):
    """The number of the first rule that lets everything of one address family through, or 0.

    A rule is for IPv4 or for IPv6. So a rule for one of them says nothing about the other.
    """
    for number in sorted(rules, key=int):
        rule = rules[number]
        action, everything = rule['RuleAction'], all(rule[field] == value for field, value in EVERYTHING.items())
        if rule['CidrBlock'] is None:
            raise ValueError(f'the rule {number} names no network')
        if everything and rule['CidrBlock'] == network:  # A rule for less, also a deny, leaves the rest to the rules after it.
            return number if action == 'allow' else 0
    return 0
