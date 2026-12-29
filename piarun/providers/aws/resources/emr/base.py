"""EMR: the clusters of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.emr.vpcs import EMRVpcs, UNKNOWN_VPC
from piarun.providers.aws.resources.vpc_counts import count_over_vpcs


class EMR(Regions):
    _children = [(EMRVpcs, 'vpcs')]

    def __init__(self, facade):
        super().__init__(service='emr', facade=facade)

    async def fetch_all(self, regions=None, excluded_regions=None, partition_name='aws', **kwargs):
        await super().fetch_all(regions, excluded_regions, partition_name, **kwargs)
        for region in self['regions'].values():
            # The place without a VPC goes away when its clusters are moved, so the Region keeps what is known about the list.
            status = region.get('vpcs', {}).get(UNKNOWN_VPC, {}).pop('clusters_inventory_status', None)
            if status:
                region['clusters_inventory_status'] = status
        self['clusters_count'] = count_over_vpcs(self['regions'], 'clusters')
