"""The snapshots that belong to the account."""
from piarun.providers.aws import get_name
from piarun.providers.aws.resources.listed import ListedInRegion, picked


def _is_public(snapshot):
    permissions = snapshot.get('CreateVolumePermissions')
    if permissions is None:
        return None  # The attribute could not be read; neither public nor private.
    return any(permission.get('Group') == 'all' for permission in permissions)


class Snapshots(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.ec2.get_snapshots(self.region), self._parse_snapshot)

    def _parse_snapshot(self, raw):
        snapshot = picked(
            raw, id='SnapshotId', description='Description', encrypted='Encrypted', kms_key_id='KmsKeyId', owner_id='OwnerId',
            progress='Progress', start_time='StartTime', state='State', volume_id='VolumeId', volume_size='VolumeSize',
            create_volume_permissions='CreateVolumePermissions')
        get_name(raw, snapshot, 'SnapshotId')
        snapshot['public'] = _is_public(raw)
        snapshot['arn'] = self._arn('ec2', snapshot['owner_id'], 'snapshot', snapshot['id'])
        return snapshot['id'], snapshot
