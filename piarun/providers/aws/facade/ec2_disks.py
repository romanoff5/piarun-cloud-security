"""Images, volumes and snapshots of EC2, and how a Region encrypts new volumes."""
import logging

from piarun.providers.aws import AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.facade.ec2_lists import EC2ListsFacade, detailed, only


def _report(subject, error, gone):
    """gone: the text in the error of a resource that was deleted meanwhile. That is only a warning."""
    message = f'Failed to read {subject}: {type(error).__name__}: {error}'
    if gone in str(error):
        logging.getLogger('scout').warning(message)
    else:
        report_failure(message)


class EC2DisksFacade(EC2ListsFacade):
    async def get_images(self, region: str) -> list:
        """The images that belong to the account."""
        return await self._every(region, 'describe_images', 'Images', Filters=only('owner-id', self.owner_id))

    async def get_volumes(self, region: str) -> list:
        """Every volume with `KeyManager`, which says who manages its key."""
        return await detailed(self._listed(region, 'describe_volumes', 'Volumes'), self._add_key_manager, region)

    async def _add_key_manager(self, volume, region):
        volume['KeyManager'] = None
        key = volume.get('KmsKeyId')
        kms_client = AWSFacadeUtils.get_client('kms', self.session, region) if key else None
        if kms_client is None:
            return
        try:
            answer = await run_concurrently(lambda: kms_client.describe_key(KeyId=key))
            volume['KeyManager'] = answer['KeyMetadata']['KeyManager']
        except Exception as error:
            _report(f'the key of the volume {volume.get("VolumeId")} in {region}', error, 'NotFoundException')

    async def get_snapshots(self, region: str) -> list:
        """The snapshots that belong to the account, with `CreateVolumePermissions` if they could be read."""
        reading = self._listed(region, 'describe_snapshots', 'Snapshots', Filters=only('owner-id', self.owner_id))
        return await detailed(reading, self._get_and_set_snapshot_attributes, region)

    async def _get_and_set_snapshot_attributes(self, snapshot, region):
        try:
            answer = await self._ask(region, 'describe_snapshot_attribute', Attribute='createVolumePermission',
                                     SnapshotId=snapshot['SnapshotId'])
            if answer is not None:
                snapshot['CreateVolumePermissions'] = answer['CreateVolumePermissions']
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('ec2', error, 'DescribeSnapshotAttribute', region)
            _report(f'who may use the snapshot {snapshot.get("SnapshotId")} in {region}', error, 'NotFound')

    async def get_ebs_encryption(self, region: str) -> dict | None:
        """The answer of AWS, or None if there is none."""
        return await self._setting(region, 'get_ebs_encryption_by_default')

    async def get_ebs_default_encryption_key(self, region: str) -> dict | None:
        """The answer of AWS, or None if there is none."""
        return await self._setting(region, 'get_ebs_default_kms_key_id')

    async def _setting(self, region, method):
        try:
            return await self._ask(region, method)
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('ec2', error, method.title().replace('_', ''), region)
            report_failure(f'{method} failed in {region}: {type(error).__name__}: {error}')
            return None

    async def _ask(self, region, method, **parameters):
        """The answer of EC2 to one request, or None if there is no client."""
        ec2 = AWSFacadeUtils.get_client('ec2', self.session, region)  # The service is named here for the permission scan.
        return None if ec2 is None else await run_concurrently(lambda: getattr(ec2, method)(**parameters))
