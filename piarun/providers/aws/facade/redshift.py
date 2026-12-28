"""Redshift clusters, and the parameter groups and security groups that they use."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, ec2_classic
from piarun.providers.aws.facade.ec2_lists import list_or_gap
from piarun.providers.aws.facade.regional_lists import empty_if_not_offered, in_vpc, once_for_region


class RedshiftFacade(AWSBaseFacade):
    def __init__(self, session=None):
        super().__init__(session)
        self._clusters_cache = {}
        self._clusters_cache_locks = {}

    async def _pages(self, region, operation, key, **only):
        return await AWSFacadeUtils.get_all_pages('redshift', region, self.session, operation, key, **only)

    async def get_clusters(self, region: str, vpc: str) -> list:
        """The clusters of one VPC. AWS is asked once for a Region."""
        reading = once_for_region(self._clusters_cache, self._clusters_cache_locks, region, self._clusters_in)
        return in_vpc(await list_or_gap(reading, region, 'describe_clusters', 'redshift'), vpc)

    async def _clusters_in(self, region):
        clusters = await self._pages(region, 'describe_clusters', 'Clusters')
        for cluster in clusters:
            cluster['VpcId'] = cluster.get('VpcId') or ec2_classic
        return clusters

    async def get_cluster_parameter_groups(self, region: str) -> list:
        reading = self._pages(region, 'describe_cluster_parameter_groups', 'ParameterGroups')
        return await list_or_gap(reading, region, 'describe_cluster_parameter_groups', 'redshift')

    async def get_cluster_security_groups(self, region: str) -> list:
        reading = self._pages(region, 'describe_cluster_security_groups', 'ClusterSecurityGroups')
        return await list_or_gap(empty_if_not_offered(reading), region, 'describe_cluster_security_groups', 'redshift')

    async def get_cluster_parameters(self, region: str, parameter_group: str) -> list:
        """The parameters of one group. An error is raised."""
        return await self._pages(region, 'describe_cluster_parameters', 'Parameters', ParameterGroupName=parameter_group)
