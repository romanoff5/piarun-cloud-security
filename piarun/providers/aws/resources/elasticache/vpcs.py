"""The VPCs of a Region with their ElastiCache clusters and subnet groups."""
from piarun.providers.aws.resources.elasticache.clusters import Clusters
from piarun.providers.aws.resources.elasticache.groups import SubnetGroups
from piarun.providers.aws.resources.vpcs import Vpcs


class ElastiCacheVpcs(Vpcs):
    _children = [(Clusters, 'clusters'), (SubnetGroups, 'subnet_groups')]
