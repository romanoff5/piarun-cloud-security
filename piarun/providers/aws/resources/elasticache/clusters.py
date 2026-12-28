"""The ElastiCache clusters of a VPC."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInVpc, renamed


class Clusters(ListedInVpc):
    async def fetch_all(self):
        facade = self.facade.elasticache
        await self._keep(facade.get_clusters(self.region, self.vpc), self._parse_cluster)
        unplaced = await facade.get_clusters_without_vpc(self.region)
        if unplaced:
            await self._keep(self._with_a_group_of_this_vpc(unplaced), self._parse_cluster)

    async def _with_a_group_of_this_vpc(self, clusters):
        """Those that are in this VPC, because one of their security groups is. The others may be in another one."""
        groups = {group['GroupId'] for group in await self.facade.ec2.get_security_groups(self.region, self.vpc)}
        return [{**cluster, 'VpcId': self.vpc} for cluster in clusters
                if any(used.get('SecurityGroupId') in groups for used in cluster.get('SecurityGroups') or [])]

    def _parse_cluster(self, raw_cluster):
        cluster = renamed(raw_cluster, name='CacheClusterId')
        return get_non_provider_id(cluster['name']), cluster
