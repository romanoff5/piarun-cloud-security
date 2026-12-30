"""ElastiCache clusters and the groups that they use."""
from piarun.providers.aws import (AWSBaseFacade, AWSFacadeUtils, IncompleteList, ec2_classic, get_and_set_concurrently,
                                  report_failure)
from piarun.providers.aws.facade.ec2_lists import list_or_gap
from piarun.providers.aws.facade.regional_lists import empty_if_not_offered, in_vpc, once_for_region


class ElastiCacheFacade(AWSBaseFacade):
    def __init__(self, session=None):
        super().__init__(session)
        self._clusters_cache = {}
        self._clusters_cache_locks = {}
        self._subnet_groups_cache = {}
        self._subnet_groups_cache_locks = {}

    async def _pages(self, region, operation, key, **only):
        return await AWSFacadeUtils.get_all_pages('elasticache', region, self.session, operation, key, **only)

    async def get_clusters(self, region: str, vpc: str) -> list:
        """The clusters of one VPC. AWS is asked once for a Region. An error is raised."""
        return in_vpc(await self._every_cluster(region), vpc)

    async def get_clusters_without_vpc(self, region: str) -> list:
        """The clusters of the Region whose VPC could not be read. An error is raised."""
        return [cluster for cluster in await self._every_cluster(region) if cluster.get('VpcId') is None]

    async def _every_cluster(self, region):
        return await once_for_region(self._clusters_cache, self._clusters_cache_locks, region, self._clusters_in)

    async def _clusters_in(self, region):
        clusters = await self._pages(region, 'describe_cache_clusters', 'CacheClusters', ShowCacheNodeInfo=True)
        await get_and_set_concurrently([self._get_and_set_vpc], clusters, region=region)
        return clusters

    async def _get_and_set_vpc(self, cluster, region):
        """A cluster knows only its subnet group, and that one knows the VPC. None if it could not be read."""
        name = cluster.get('CacheSubnetGroupName')
        if not name:
            cluster['VpcId'] = ec2_classic
            return
        cluster['VpcId'] = None
        try:
            groups = await self._subnet_groups_in(region, CacheSubnetGroupName=name)
            if groups or not isinstance(groups, IncompleteList):  # A refusal has its gap. An empty answer needs one.
                cluster['VpcId'] = groups[0]['VpcId']
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('elasticache', error, 'DescribeCacheSubnetGroups', region)
            report_failure(f'The VPC of the cluster {cluster.get("CacheClusterId")} in {region} was not read: '
                           f'{type(error).__name__}: {error}')

    async def get_subnet_groups(self, region: str, vpc: str) -> list:
        """The subnet groups of one VPC. AWS is asked once for a Region. An error is raised."""
        return in_vpc(await once_for_region(
            self._subnet_groups_cache, self._subnet_groups_cache_locks, region, self._subnet_groups_in), vpc)

    async def _subnet_groups_in(self, region, **only):
        return await self._pages(region, 'describe_cache_subnet_groups', 'CacheSubnetGroups', **only)

    async def get_security_groups(self, region: str) -> list:
        return await self._groups(region, 'describe_cache_security_groups', 'CacheSecurityGroups')

    async def get_parameter_groups(self, region: str) -> list:
        return await self._groups(region, 'describe_cache_parameter_groups', 'CacheParameterGroups')

    async def _groups(self, region, operation, key):
        """Groups of a Region, of a kind that some accounts do not have."""
        reading = empty_if_not_offered(self._pages(region, operation, key))
        return await list_or_gap(reading, region, operation, 'elasticache')
