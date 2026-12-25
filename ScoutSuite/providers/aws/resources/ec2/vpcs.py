from ScoutSuite.providers.aws.resources.vpcs import Vpcs
from ScoutSuite.providers.aws.resources.ec2.instances import EC2Instances
from ScoutSuite.providers.aws.resources.ec2.securitygroups import SecurityGroups
from ScoutSuite.providers.aws.resources.ec2.networkinterfaces import NetworkInterfaces


class Ec2Vpcs(Vpcs):
    _children = [
        (EC2Instances, 'instances'),
        (SecurityGroups, 'security_groups'),
        (NetworkInterfaces, 'network_interfaces')
    ]

    async def fetch_all(self):
        await super().fetch_all()
        # "Not used" and "no instances" are conclusions about these two lists, so keep whether they were read.
        failed = getattr(self.facade.ec2, 'failed_vpc_listings', set())
        for vpc_id, vpc in self.items():
            vpc['instances_inventory_status'] = (
                'failed' if (self.region, vpc_id, 'instances') in failed else 'complete')
            for group in vpc.get('security_groups', {}).values():
                group['usage_inventory_status'] = (
                    'failed' if (self.region, vpc_id, 'network_interfaces') in failed else 'complete')
