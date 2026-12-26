"""The VPCs of a Region with their instances, security groups and network interfaces."""
from piarun.providers.aws.resources.ec2.instances import EC2Instances
from piarun.providers.aws.resources.ec2.network_interfaces import NetworkInterfaces
from piarun.providers.aws.resources.ec2.security_groups import SecurityGroups
from piarun.providers.aws.resources.ec2.vpc_reviews import add_inventory_status
from piarun.providers.aws.resources.vpcs import Vpcs


class Ec2Vpcs(Vpcs):
    _children = [(EC2Instances, 'instances'), (SecurityGroups, 'security_groups'),
                 (NetworkInterfaces, 'network_interfaces')]

    async def fetch_all(self):
        await super().fetch_all()
        add_inventory_status(self, self.region, self.facade.ec2.failed_vpc_listings)
