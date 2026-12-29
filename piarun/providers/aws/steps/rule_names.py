"""Names in the rules of security groups: of the groups and of the networks that they let in or out."""
import logging

from piarun.providers.aws.steps.security_groups import SECURITY_GROUPS, SIDES, security_group
from piarun.providers.aws.steps.walk import join_each


def name_grants(data):
    """Show the names of the security groups that a rule names by ID."""
    def join(keys, group):
        for side in SIDES:
            join_each(f'The {side} rule of the security group {"/".join(keys)} for', group,
                      f'rules.{side}.protocols.*.ports.*', lambda _, rule: _name_grants_of(rule, data, keys))
    join_each('The rules of the security group', data.services['ec2'], SECURITY_GROUPS, join)


def _name_grants_of(rule, data, group_keys):
    for grant in rule.get('security_groups', []):
        _name_grant(grant, data, *group_keys)


def _name_grant(grant, data, region, vpc, rule_group):
    """rule_group: ID of the group that has the rule"""
    group_id = grant['GroupId']
    if group_id != rule_group:
        if grant.get('UserId') != data.account_id:
            if 'PeeringStatus' not in grant:
                logging.getLogger('scout').warning(
                    'The security group %s in a rule of %s belongs to another account', group_id, rule_group)
            return
        vpc = grant.get('VpcId', vpc)
    try:
        group = security_group(data, region, vpc, group_id)
    except LookupError:
        grant['GroupName'] = None
    else:
        grant['GroupName'] = group['name']


def name_networks(data):
    """Show the names of networks, if the user gave a file with names."""
    if data.network_names is None:
        return

    def join(keys, group):
        for side in SIDES:
            join_each(f'The {side} networks of the security group {"/".join(keys)} for', group,
                      f'rules.{side}.protocols.*', lambda _, protocol: _name_networks_of(protocol, data.network_names))
    join_each('The networks of the security group', data.services['ec2'], SECURITY_GROUPS, join)


def _name_networks_of(protocol, names):
    for port in protocol.get('ports', {}).values():
        names.add_to(port)
