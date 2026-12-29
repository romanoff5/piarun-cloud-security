"""The security groups of load balancers, and the TLS policies of the classic ones."""
from piarun.providers.aws.steps.classic_tls import describe_tls_policies
from piarun.providers.aws.steps.listeners import listeners_of, reached
from piarun.providers.aws.steps.walk import MISSING, join_each, reported

VERDICTS = {'ingress': 'valid_inbound_rules', 'egress': 'valid_outbound_rules'}


def join_groups_of_balancers(data):
    """Show the groups of a load balancer with the rules that EC2 has, and whether the rules fit its listeners."""
    join_each('The security groups of the load balancer', data.services['elbv2'], 'regions.*.vpcs.*.lbs.*',
              lambda keys, balancer: _join_groups(balancer, data.services['ec2']['regions'], *keys[:2]), fails=MISSING)


def _join_groups(balancer, regions_of_ec2, region, vpc):
    """Every load balancer gets its own entry of a group, because the group can fit one and not the other."""
    known, listeners = regions_of_ec2[region]['vpcs'][vpc].get('security_groups', {}), listeners_of(balancer)
    for index, entry in enumerate(balancer['security_groups']):
        if known:
            group_id = entry['GroupId']
            for field in VERDICTS.values():
                known.get(group_id, {}).pop(field, None)  # Older reports have the verdict of one load balancer in the group.
            entry = {**known.get(group_id, entry), 'GroupId': group_id}
        balancer['security_groups'][index] = {**entry, **_verdicts(entry, listeners)}


def add_later_details(data):
    """Give the entries of the load balancers what later steps added to the groups in EC2, such as their users."""
    def add(keys, balancer):
        vpc = data.services['ec2']['regions'].get(keys[0], {}).get('vpcs', {}).get(keys[1], {})
        for entry in balancer['security_groups']:
            entry.update(vpc.get('security_groups', {}).get(entry.get('GroupId'), {}))
    join_each('The details of the security groups of', data.services['elbv2'], 'regions.*.vpcs.*.lbs.*', add)


def _verdicts(group, listeners):
    """For each direction with rules: whether one of them has the port of a listener. This is no finding."""
    found = {}
    for side, field in VERDICTS.items():
        protocols = group.get('rules', {}).get(side, {}).get('protocols', {})
        ports = [(name, port) for name, protocol in protocols.items() for port in protocol['ports']]
        if ports:
            found[field] = any(reached(name, port, listeners) for name, port in ports)
    return found


def describe_classic_tls(data):
    """A failure costs the Regions after it too."""
    with reported('The TLS policies of Classic Load Balancers'):
        for region in data.services['elb'].get('regions', {}).values():
            if region != {}:
                describe_tls_policies(region)
