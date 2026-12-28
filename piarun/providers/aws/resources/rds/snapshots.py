"""The RDS snapshots of a VPC, those of instances and those of clusters."""
from piarun.providers.aws.resources.listed import ListedInVpc
from piarun.providers.aws.resources.rds.snapshot_fields import snapshot_of


class Snapshots(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.rds.get_snapshots(self.region, self.vpc), self._parse_snapshot)

    def _parse_snapshot(self, raw_snapshot):
        snapshot = snapshot_of(raw_snapshot)
        return snapshot['id'], snapshot
