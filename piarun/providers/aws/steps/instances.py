"""Where EC2 instances are, and the roles and networks that they use."""
from piarun.providers.aws.steps.instance_inventory import (
    add_instances, add_inventory_status, add_to_subnets, inventory_status)
from piarun.providers.aws.steps.walk import MISSING, failure_count, join_each, reported


def count_zones(data):
    """Count the Regions with instances, and the availability zones that they use in each Region."""
    ec2, used = data.services['ec2'], 0
    for name, region in ec2['regions'].items():
        with reported(f'The availability zones of instances in {name}'):
            has_instances = region['instances_count'] > 0
            region['instances_availability_zones'] = len({
                instance.get('availability_zone') for vpc in region['vpcs'].values()
                for instance in vpc['instances'].values()})
            used += has_instances
    ec2['number_of_regions_with_instances'] = used


def _instances_of_profiles(ec2):
    """{ID of an instance profile: IDs of the instances that use it}"""
    found = {}

    def add(keys, instance):
        profile = instance['IamInstanceProfile']
        if profile and profile.get('Id'):
            found.setdefault(profile['Id'], []).append(keys[-1])
    join_each('The instances for roles in', ec2, 'regions.*.vpcs.*', lambda keys, vpc: join_each(
        f'The role of the instance in {"/".join(keys)}', vpc, 'instances.*', add), fails=MISSING)
    return found


def name_instances_of_roles(data):
    ec2, roles, before = data.services['ec2'], data.services['iam']['roles'], failure_count()
    instances = _instances_of_profiles(ec2)
    for key, role in roles.items():
        with reported(f'The instances of the role {key}'):
            add_instances(role, instances)
    status = None
    with reported('Whether every instance is known'):
        status = inventory_status(ec2, data.regions_limited)
    if failure_count() > before and data.regions_limited is not None:
        status = 'failed'  # Otherwise a role could look unused.
    add_inventory_status([role for role in roles.values() if role is not None], status)


def _instances_by_vpc(ec2):
    """{(Region, VPC): its instances}. An ID that appears again keeps its position and gets the later place."""
    found, by_vpc = {}, {}

    def in_vpc(place, vpc):
        def add(_, instance):
            key = instance['id']
            found[key] = {'id': key, 'region': place[0], 'vpc': place[1], 'SubnetId': instance['SubnetId']}
        if ec2['regions'][place[0]]['instances_count'] > 0 and vpc['instances_count'] > 0:
            join_each(f'The network of the instance in {"/".join(place)}', vpc, 'instances.*', add, fails=MISSING)
    join_each('The instances for the network', ec2, 'regions.*.vpcs.*', in_vpc, fails=MISSING)
    for instance in found.values():
        by_vpc.setdefault((instance['region'], instance['vpc']), []).append(instance)
    return by_vpc


def name_instances_of_networks(data):
    """Name the instances in their VPC, and then in their subnet."""
    regions = data.services['vpc']['regions']
    for (region, vpc), instances in _instances_by_vpc(data.services['ec2']).items():
        with reported(f'The instances of the VPC {vpc} in {region}'):
            listed = regions[region]['vpcs'][vpc].setdefault('instances', [])
            known = set(listed)  # A saved report has them already, and a VPC can have thousands.
            listed.extend(instance['id'] for instance in instances if instance['id'] not in known)
            add_to_subnets(regions, instances)
