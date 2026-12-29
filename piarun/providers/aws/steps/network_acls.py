"""The subnets of network ACLs, and whether an ACL lets everything through."""
from functools import partial

from piarun.providers.aws.steps.security_groups import SIDES
from piarun.providers.aws.steps.walk import EMPTY, join_each, reported

EVERYTHING = {'RuleAction': 'allow', 'CidrBlock': '0.0.0.0/0', 'port_range': '1-65535', 'protocol': 'ALL'}


def join_network_acls(data):
    join_each('The network ACL', data.services['vpc'], 'regions.*.vpcs.*.network_acls.*', partial(_join_acl, data), fails=EMPTY)


def _join_acl(data, keys, acl):
    region, vpc, key = keys
    with reported(f'The subnets of the network ACL {key} in {region}'):
        subnets = data.services['vpc']['regions'][region]['vpcs'][vpc]
        for association in acl['Associations']:
            subnets['subnets'][association['SubnetId']]['network_acl'] = key
    with reported(f'The rules of the network ACL {key} in {region}'):
        for side in SIDES:
            rules = acl['rules'][side]
            number = _rule_for_everything(rules)
            acl[f'allow_all_{side}_traffic'] = number
            acl[f'use_default_{side}_rules'] = len(rules) == 2 and int(number) == 100


def _rule_for_everything(rules):
    """The number of the first rule that lets everything through, or 0."""
    for number in sorted(rules, key=int):
        rule = rules[number]
        if rule['RuleAction'] == 'deny':
            return 0  # Open question (X-07): the rule can deny less than the later one allows.
        if all(rule[field] == value for field, value in EVERYTHING.items()):
            return number
    return 0
