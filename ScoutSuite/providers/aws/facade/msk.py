"""Read-only configuration of MSK (managed Kafka) clusters."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.utils import map_concurrently


class MSKFacade(ListingFacade):
    SCOPE = 'msk'

    async def get_clusters(self, region):
        client = AWSFacadeUtils.get_client('kafka', self.session, region)
        clusters = await self._pages(client, region, 'list_clusters_v2', 'ClusterInfoList')
        await map_concurrently(self._add_policy, clusters, region=region, client=client)
        return clusters

    async def _add_policy(self, cluster, region, client):
        # AWS answers NotFoundException when a cluster has no policy.
        cluster['_policy'] = await self._read(
            client, region, 'get_cluster_policy', absent=('NotFoundException',), ClusterArn=cluster['ClusterArn'])
