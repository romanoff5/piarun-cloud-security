"""Numbers of resources that are listed by VPC, for the Regions above them."""


def count_over_vpcs(regions: dict, name: str) -> int:
    """Set `NAME_count` of each Region to the sum over its VPCs. Returns the sum over the Regions."""
    count = f'{name}_count'
    for region in regions.values():
        region[count] = sum(vpc.get(count, 0) for vpc in region.get('vpcs', {}).values())
    return sum(region[count] for region in regions.values())
