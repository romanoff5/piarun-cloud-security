"""The EMR clusters of a Region."""
from piarun.providers.aws.resources.listed import ListedInRegion


class EMRClusters(ListedInRegion):
    TELLS_IF_INCOMPLETE = True

    async def fetch_all(self):
        await self._keep(self.facade.emr.get_clusters(self.region), self._parse_cluster)

    def _parse_cluster(self, raw_cluster):
        cluster = dict(raw_cluster)
        cluster.update(id=cluster.pop('Id'), name=cluster.pop('Name'), arn=cluster.pop('ClusterArn'))
        return cluster['id'], cluster
