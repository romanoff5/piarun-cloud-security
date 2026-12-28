"""The place of EMR clusters whose VPC is not known yet."""
from piarun.providers.aws import AWSCompositeResources, RegionResources
from piarun.providers.aws.resources.emr.clusters import EMRClusters

UNKNOWN_VPC = 'EMR-UNKNOWN-VPC'


class EMRVpcs(RegionResources, AWSCompositeResources):
    """AWS does not name the VPC of a cluster. A later step of the scan finds it and moves the cluster there."""

    _children = [(EMRClusters, 'clusters')]

    async def fetch_all(self):
        self[UNKNOWN_VPC] = {}
        await self._fetch_children(self[UNKNOWN_VPC], {'region': self.region})
