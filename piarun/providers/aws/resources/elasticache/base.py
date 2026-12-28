"""ElastiCache: clusters and subnet groups by VPC, security groups and parameter groups of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.elasticache.groups import ParameterGroups, SecurityGroups
from piarun.providers.aws.resources.elasticache.vpcs import ElastiCacheVpcs
from piarun.providers.aws.resources.vpc_counts import count_over_vpcs


class ElastiCache(Regions):
    _children = [(ElastiCacheVpcs, 'vpcs'), (SecurityGroups, 'security_groups'), (ParameterGroups, 'parameter_groups')]

    def __init__(self, facade):
        super().__init__(service='elasticache', facade=facade)

    async def fetch_all(self, regions=None, excluded_regions=None, partition_name='aws', **kwargs):
        await super().fetch_all(regions, excluded_regions, partition_name, **kwargs)
        self['clusters_count'] = count_over_vpcs(self['regions'], 'clusters')
        count_over_vpcs(self['regions'], 'subnet_groups')
        del self['parameter_groups_count']  # An account has hundreds of them that nobody made.
