"""Where the steps find security groups."""

SECURITY_GROUPS = 'regions.*.vpcs.*.security_groups.*'
SIDES = ('ingress', 'egress')


def security_group(data, region, vpc, group_id):
    """The group in EC2. A LookupError says that EC2 does not have it."""
    try:
        return data.services['ec2']['regions'][region]['vpcs'][vpc]['security_groups'][group_id]
    except KeyError:
        raise LookupError(f'EC2 has no security group {group_id} in {vpc} of {region}') from None
