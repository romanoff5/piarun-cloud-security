"""The ElastiCache clusters of a VPC."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInVpc, renamed


class Clusters(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.elasticache.get_clusters(self.region, self.vpc), self._parse_cluster)

    def _parse_cluster(self, raw_cluster):
        cluster = renamed(raw_cluster, name='CacheClusterId')
        return get_non_provider_id(cluster['name']), cluster
