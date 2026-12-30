"""The VPCs of a Region with their network ACLs and subnets."""
from piarun.providers.aws.resources.vpc.default_vpc_usage import add_usage
from piarun.providers.aws.resources.vpc.network_acls import NetworkACLs
from piarun.providers.aws.resources.vpc.subnets import Subnets
from piarun.providers.aws.resources.vpcs import Vpcs


class RegionalVpcs(Vpcs):
    TELLS_IF_INCOMPLETE = True  # A VPC that a peering connection names, and that is not here, may have been deleted.
    _children = [(NetworkACLs, 'network_acls'), (Subnets, 'subnets')]

    async def fetch_all(self):
        await super().fetch_all()
        await add_usage(self.facade.ec2, self.region, self.values())
