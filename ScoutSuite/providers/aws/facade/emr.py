from ScoutSuite.core.console import print_exception
from ScoutSuite.bridge.aws_base import AWSBaseFacade, AWSFacadeUtils, map_concurrently, run_concurrently


class EMRFacade(AWSBaseFacade):
    async def get_clusters(self, region):

        try:
            cluster_list = await AWSFacadeUtils.get_all_pages('emr', region, self.session, 'list_clusters', 'Clusters')
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('emr', e, 'ListClusters')
            print_exception(f'Failed to get EMR clusterss: {e}')
            return []
        else:
            return await map_concurrently(self._get_cluster, cluster_list, region=region)

    async def _get_cluster(self, listed: dict, region: str):
        client = AWSFacadeUtils.get_client('emr', self.session, region)
        try:
            return await run_concurrently(lambda: client.describe_cluster(ClusterId=listed['Id'])['Cluster'])
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('emr', e, 'DescribeCluster', region=region)
            print_exception(f'Failed to describe EMR cluster: {e}')
            return {**listed, 'details_collection_status': 'failed'}  # ID, name, ARN and status are known (X-45).
