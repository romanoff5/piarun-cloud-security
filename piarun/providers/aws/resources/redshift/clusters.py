"""The Redshift clusters of a VPC."""
from piarun.providers.aws.resources.listed import ListedInVpc, renamed


class Clusters(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.redshift.get_clusters(self.region, self.vpc), self._parse_cluster)

    def _parse_cluster(self, raw_cluster):
        cluster = renamed(raw_cluster, name='ClusterIdentifier')
        cluster['arn'] = self._arn('redshift', self.facade.owner_id, 'cluster', cluster['name'])
        return cluster['name'], cluster
