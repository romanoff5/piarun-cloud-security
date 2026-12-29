"""Where EC2 instances are, and the roles and networks that they use."""
from piarun.providers.aws.steps.instance_inventory import (
    add_instances, add_inventory_status, add_to_subnets, inventory_status)


def _with_instances(places):
    """The Regions or VPCs that have instances, with their names."""
    return [(name, place) for name, place in places.items() if place['instances_count'] > 0]


def count_zones(data):
    """Count the Regions with instances, and the availability zones that they use in each Region."""
    regions = data.services['ec2']['regions']
    data.services['ec2']['number_of_regions_with_instances'] = len(_with_instances(regions))
    for region in regions.values():
        region['instances_availability_zones'] = len({
            instance.get('availability_zone') for vpc in region['vpcs'].values() for instance in vpc['instances'].values()})


def _instances_of_profiles(ec2):
    """{ID of an instance profile: IDs of the instances that use it}"""
    found = {}
    for region in ec2['regions'].values():
        for vpc in region['vpcs'].values():
            for key, instance in vpc.get('instances', {}).items():
                profile = instance['IamInstanceProfile']
                if profile and profile.get('Id'):
                    found.setdefault(profile['Id'], []).append(key)
    return found


def name_instances_of_roles(data):
    ec2, roles = data.services['ec2'], data.services['iam']['roles'].values()
    instances = _instances_of_profiles(ec2)
    for role in roles:
        add_instances(role, instances)
    add_inventory_status(roles, inventory_status(ec2, data.regions_limited))


def _placed_instances(ec2):
    """Every instance once. An ID that appears again keeps its position and gets the later place."""
    found = {}
    for region_name, region in _with_instances(ec2['regions']):
        for vpc_name, vpc in _with_instances(region['vpcs']):
            for instance in vpc['instances'].values():
                key = instance['id']
                found[key] = {'id': key, 'region': region_name, 'vpc': vpc_name, 'SubnetId': instance['SubnetId']}
    return list(found.values())


def name_instances_of_networks(data):
    """Name the instances in their VPC, and then in their subnet."""
    regions, instances = data.services['vpc']['regions'], _placed_instances(data.services['ec2'])
    by_vpc = {}
    for instance in instances:
        by_vpc.setdefault((instance['region'], instance['vpc']), []).append(instance['id'])
    for (region, vpc), found in by_vpc.items():
        listed = regions[region]['vpcs'][vpc].setdefault('instances', [])
        known = set(listed)  # A saved report has them already, and a VPC can have thousands.
        listed.extend(key for key in found if key not in known)
    add_to_subnets(regions, instances)
