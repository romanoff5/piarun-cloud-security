"""RDS instances, snapshots and groups. Clusters are read by their resources, and proxies by `RDSProxiesFacade`."""
from piarun.providers.aws import AWSFacadeUtils, ec2_classic, get_and_set_concurrently, report_failure
from piarun.providers.aws.facade.rds_details import RDSDetailsFacade
from piarun.providers.aws.facade.regional_lists import in_vpc, once_for_region


class RDSFacade(RDSDetailsFacade):
    """Methods with a VPC ask AWS once for a Region."""

    def __init__(self, session=None):
        super().__init__(session)
        self._instances_cache = {}
        self._regional_instances_cache_locks = {}
        self._snapshots_cache = {}
        self._regional_snapshots_cache_locks = {}
        self._subnet_groups_cache = {}
        self._regional_subnet_groups_cache_locks = {}

    async def _pages(self, region, operation, key):
        return await AWSFacadeUtils.get_all_pages('rds', region, self.session, operation, key)

    async def _list_or_gap(self, reading, operation):
        """The list that is being read. If that raises: a gap, a message and []."""
        try:
            return await reading
        except Exception as error:
            self._record_incomplete(operation + 'Incomplete')
            report_failure(f'{operation} failed: {type(error).__name__}: {error}')
            return []

    async def get_instances(self, region: str, vpc: str) -> list:
        return in_vpc(await self._list_or_gap(self._cache_instances(region), 'DescribeDBInstances'), vpc)

    async def _cache_instances(self, region):
        return await once_for_region(
            self._instances_cache, self._regional_instances_cache_locks, region, self._instances_in)

    async def _instances_in(self, region):
        instances = await self._pages(region, 'describe_db_instances', 'DBInstances')
        for instance in instances:
            instance['VpcId'] = (instance.get('DBSubnetGroup') or {}).get('VpcId') or ec2_classic
        details = [self._get_and_set_instance_clusters, self._get_and_set_instance_tags]
        await get_and_set_concurrently(details, instances, region=region)
        return instances

    async def get_snapshots(self, region: str, vpc: str) -> list:
        """The snapshots of instances, then those of clusters. If one of the lists fails, the other one is still there."""
        return in_vpc(await self._list_or_gap(self._cache_snapshots(region), 'DescribeDBSnapshots'), vpc)

    async def _cache_snapshots(self, region):
        return await once_for_region(
            self._snapshots_cache, self._regional_snapshots_cache_locks, region, self._snapshots_in)

    async def _snapshots_in(self, region):
        # Both have the same gap. The messages say which of them failed.
        of_instances = await self._list_or_gap(
            self._pages(region, 'describe_db_snapshots', 'DBSnapshots'), 'DescribeDBSnapshots')
        of_clusters = await self._list_or_gap(
            self._pages(region, 'describe_db_cluster_snapshots', 'DBClusterSnapshots'), 'DescribeDBSnapshots')
        await get_and_set_concurrently([self._get_and_set_snapshot_attributes], of_instances, region=region)
        await get_and_set_concurrently([self._get_and_set_cluster_snapshot_attributes], of_clusters, region=region)
        snapshots = [*of_instances, *of_clusters]
        for snapshot in snapshots:
            snapshot['VpcId'] = snapshot.get('VpcId') or ec2_classic
        return snapshots

    async def get_subnet_groups(self, region: str, vpc: str) -> list:
        reading = once_for_region(
            self._subnet_groups_cache, self._regional_subnet_groups_cache_locks, region, self._subnet_groups_in)
        return in_vpc(await self._list_or_gap(reading, 'DescribeDBSubnetGroups'), vpc)

    async def _subnet_groups_in(self, region):
        return await self._pages(region, 'describe_db_subnet_groups', 'DBSubnetGroups')

    async def get_parameter_groups(self, region: str) -> list:
        """The parameter groups with their parameters. If those could not be read, there is a gap and `Parameters` is {}."""
        reading = self._pages(region, 'describe_db_parameter_groups', 'DBParameterGroups')
        groups = await self._list_or_gap(reading, 'DescribeDBParameterGroups')
        await get_and_set_concurrently([self._get_and_set_parameters], groups, region=region)
        return groups

    async def get_security_groups(self, region: str) -> list:
        reading = self._pages(region, 'describe_db_security_groups', 'DBSecurityGroups')
        return await self._list_or_gap(reading, 'DescribeDBSecurityGroups')
