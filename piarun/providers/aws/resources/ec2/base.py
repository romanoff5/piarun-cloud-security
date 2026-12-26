"""EC2 in every Region: what is in its VPCs, images, snapshots, volumes and settings."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.ec2.images import Images
from piarun.providers.aws.resources.ec2.regional_settings import RegionalSettings
from piarun.providers.aws.resources.ec2.snapshots import Snapshots
from piarun.providers.aws.resources.ec2.volumes import Volumes
from piarun.providers.aws.resources.ec2.vpc_reviews import review
from piarun.providers.aws.resources.ec2.vpcs import Ec2Vpcs

COUNTED_IN_VPCS = ('instances_count', 'security_groups_count', 'network_interfaces_count')


class EC2(Regions):
    _children = [(Ec2Vpcs, 'vpcs'), (Images, 'images'), (Snapshots, 'snapshots'), (Volumes, 'volumes'),
                 (RegionalSettings, 'regional_settings')]

    def __init__(self, facade):
        super().__init__(service='ec2', facade=facade)

    async def fetch_all(self, regions=None, excluded_regions=None, partition_name='aws', **kwargs):
        await super().fetch_all(regions, excluded_regions, partition_name, **kwargs)
        found = self['regions'].values()
        for region in found:
            review(region['vpcs'])
            region.update({count: sum(vpc.get(count, 0) for vpc in region['vpcs'].values()) for count in COUNTED_IN_VPCS})
        self.update({count: sum(region[count] for region in found) for count in COUNTED_IN_VPCS})
