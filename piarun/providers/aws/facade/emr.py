"""EMR clusters with their description."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, IncompleteList, map_concurrently, report_failure, run_concurrently


class EMRFacade(AWSBaseFacade):
    async def get_clusters(self, region: str) -> list:
        """The clusters in the order of AWS. One without its description has `details_collection_status`."""
        try:
            listed = await AWSFacadeUtils.get_all_pages('emr', region, self.session, 'list_clusters', 'Clusters')
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('emr', error, 'ListClusters', region)
            report_failure(f'ListClusters failed in {region}: {type(error).__name__}: {error}')
            return IncompleteList()
        return type(listed)(await map_concurrently(self._get_cluster, listed, region=region))  # An IncompleteList stays one.

    async def _get_cluster(self, listed, region):
        try:
            client = AWSFacadeUtils.get_client('emr', self.session, region)
            answer = await run_concurrently(lambda: client.describe_cluster(ClusterId=listed['Id']))
            return {**listed, **answer['Cluster']}
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('emr', error, 'DescribeCluster', region)
            report_failure(f'Failed to read the cluster {listed.get("Id")} in {region}: {type(error).__name__}: {error}')
            return {**listed, 'details_collection_status': 'failed'}
