"""The VPCs of a Region with their Redshift clusters."""
from piarun.providers.aws.resources.redshift.clusters import Clusters
from piarun.providers.aws.resources.vpcs import Vpcs


class RedshiftVpcs(Vpcs):
    _children = [(Clusters, 'clusters')]
