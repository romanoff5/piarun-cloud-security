"""The EMR clusters of a Region."""
from piarun.providers.aws.resources.listed import ListedInRegion


class EMRClusters(ListedInRegion):
    TELLS_IF_INCOMPLETE = True

    async def fetch_all(self):
        await self._keep(self.facade.emr.get_clusters(self.region), self._parse_cluster)

    def _parse_cluster(self, raw_cluster):
        """Only the ID is necessary: the ARN is made of it, and it stands for a name that AWS left out."""
        cluster = dict(raw_cluster)
        key, name, arn = cluster.pop('Id'), cluster.pop('Name', None), cluster.pop('ClusterArn', None)
        cluster.update(id=key, name=name or key,
                       arn=arn or self._arn('elasticmapreduce', self.facade.owner_id, 'cluster', key))
        return key, cluster
