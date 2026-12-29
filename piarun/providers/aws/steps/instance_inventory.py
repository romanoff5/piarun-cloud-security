"""The instances of roles and subnets, and whether every instance of the account was listed."""
from piarun.providers.run_context import get_current_run_context


def add_to_subnets(regions, instances):
    """Name every instance in its subnet. regions: those of the service VPC."""
    for instance in instances:
        vpc = regions[instance['region']]['vpcs'].get(instance['vpc'], {})
        subnet = vpc.get('subnets', {}).get(instance['SubnetId'])  # Without the list of subnets, which is a recorded gap.
        if subnet is not None and instance['id'] not in subnet.setdefault('instances', []):
            subnet['instances'].append(instance['id'])


def add_instances(role, instances_of_profiles):
    """instances_of_profiles: {ID of an instance profile: IDs of the instances that use it}"""
    used = {key: profile for key, profile in role['instance_profiles'].items() if key in instances_of_profiles}
    for key, profile in used.items():
        profile['instances'] = instances_of_profiles[key]
    role['instances_count'] = sum(len(profile['instances']) for profile in used.values())


def add_inventory_status(roles, inventory):
    if inventory is not None:
        for role in roles:
            unlisted = role.get('instance_profiles_inventory_status') == 'failed'
            role['instances_inventory_status'] = 'failed' if unlisted else inventory


def inventory_status(ec2, regions_limited):
    """Whether every instance of the account was listed. None for a saved report, which has its own answer."""
    if regions_limited is None:
        return None
    context = get_current_run_context()
    unlisted = context is not None and any(
        issue['scope'] == 'ec2' and issue['reason_code'].startswith('DescribeVpcs')
        for issue in context.collection_issues)
    failed = unlisted or any(
        vpc.get('instances_inventory_status') != 'complete'
        for region in ec2['regions'].values() for vpc in region['vpcs'].values())
    return 'failed' if failed else 'regions_limited' if regions_limited else 'complete'
