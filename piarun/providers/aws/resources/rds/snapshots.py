"""The RDS snapshots of a VPC, those of instances and those of clusters."""
from functools import partial

from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInVpc
from piarun.providers.aws.resources.rds.snapshot_fields import snapshot_of


class Snapshots(ListedInVpc):
    async def fetch_all(self):
        await self._keep_both_kinds(self.facade.rds.get_snapshots(self.region, self.vpc))

    async def _keep_both_kinds(self, reading):
        """Add every snapshot of a list that is being read. The names of the cluster snapshots are needed before the first."""
        listed = await reading
        of_clusters = {raw_snapshot.get('DBClusterSnapshotIdentifier') for raw_snapshot in listed}
        await self._add_entries(listed, partial(self._parse_snapshot, of_clusters=of_clusters))

    def _parse_snapshot(self, raw_snapshot, of_clusters=frozenset()):
        """of_clusters: the names of the cluster snapshots in this VPC. An instance snapshot can have the same name."""
        snapshot = snapshot_of(raw_snapshot)
        if not snapshot['is_cluster'] and snapshot['name'] in of_clusters:
            # The cluster snapshot keeps the name as its ID, because saved exceptions for that ID mean it.
            snapshot['id'] = get_non_provider_id(snapshot['arn'] or f'snapshot:{snapshot["name"]}')
        return snapshot['id'], snapshot
