"""Region and VPC of subnets and security groups, for resources that name only the ID."""
from piarun.providers.aws.steps.security_groups import SECURITY_GROUPS
from piarun.providers.aws.steps.walk import join_each


def _adding_to(places):
    """An ID that appears again keeps its first place."""
    def add(keys, _):
        region, vpc, key = keys
        places.setdefault(key, {'region': region, 'vpc_id': vpc})
    return add


def place_subnets(data):
    # This step needs no service. The steps that need the VPCs tell if there is no data.
    join_each('The subnet', data.services['vpc'] or {}, 'regions.*.vpcs.*.subnets.*', _adding_to(data.subnet_places))


def place_groups(data):
    join_each('The security group', data.services['ec2'], SECURITY_GROUPS, _adding_to(data.group_places))
