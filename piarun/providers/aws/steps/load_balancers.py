"""The security groups of load balancers, and the TLS policies of the classic ones."""
from piarun.providers.aws.steps.classic_tls import describe_tls_policies
from piarun.providers.aws.steps.walk import reported


def join_groups_of_balancers(data):
    """Show the groups of a load balancer with the rules that EC2 has, and whether the rules fit its listeners."""
    for region_name, region in data.services['elbv2']['regions'].items():
        for vpc_name, vpc in region['vpcs'].items():
            for balancer in vpc['lbs'].values():
                _join_groups(balancer, data.services['ec2']['regions'], region_name, vpc_name)


def _join_groups(balancer, regions_of_ec2, region, vpc):
    groups = balancer['security_groups']
    for index, entry in enumerate(groups):
        known = regions_of_ec2[region]['vpcs'][vpc].get('security_groups', {})
        if known and entry['GroupId'] in known:
            group_id = entry['GroupId']
            groups[index] = entry = known[group_id]
            entry['GroupId'] = group_id
        _judge_rules(entry, balancer, 'ingress', 'valid_inbound_rules')
        _judge_rules(entry, balancer, 'egress', 'valid_outbound_rules')


def _judge_rules(group, balancer, side, field):
    protocols = group.get('rules', {}).get(side, {}).get('protocols', {})
    ports = [port for protocol in protocols.values() for port in protocol['ports']]
    if ports:
        # Open question: only the last port decides.
        group[field] = ports[-1] == 'N/A' or ports[-1] in balancer['listeners']


def describe_classic_tls(data):
    """A failure costs the Regions after it too."""
    with reported('The TLS policies of Classic Load Balancers'):
        for region in data.services['elb'].get('regions', {}).values():
            if region != {}:
                describe_tls_policies(region)
