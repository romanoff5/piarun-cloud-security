"""EFS file systems with their tags and mount targets."""
from piarun.providers.aws import AWSFacadeUtils, get_and_set_concurrently, run_concurrently
from piarun.providers.aws.facade.details import failure_reported
from piarun.providers.aws.facade.ec2_lists import list_or_gap
from piarun.providers.aws.facade.efs_tags import EFSTagsFacade


class EFSFacade(EFSTagsFacade):
    def _client_in(self, region):
        return AWSFacadeUtils.get_client('efs', self.session, region)

    async def _pages(self, region, operation, key, **only):
        return await AWSFacadeUtils.get_all_pages('efs', region, self.session, operation, key, **only)

    async def get_file_systems(self, region: str) -> list:
        reading = self._pages(region, 'describe_file_systems', 'FileSystems')
        file_systems = await list_or_gap(reading, region, 'describe_file_systems', 'efs')
        details = [self._get_and_set_tags, self._get_and_set_mount_targets]
        await get_and_set_concurrently(details, file_systems, region=region)
        return file_systems

    async def _get_and_set_mount_targets(self, file_system, region):
        file_system['MountTargets'] = {}
        name = file_system['FileSystemId']
        with failure_reported(f'the mount targets of the file system {name} in {region}'):
            targets = await self._pages(region, 'describe_mount_targets', 'MountTargets', FileSystemId=name)
            file_system['MountTargets'] = {target['MountTargetId']: target for target in targets}
            await get_and_set_concurrently([self._get_and_set_security_groups], targets, region=region)

    async def _get_and_set_security_groups(self, target, region):
        name = target['MountTargetId']
        with failure_reported(f'the security groups of the mount target {name} in {region}'):
            client = self._client_in(region)
            answer = await run_concurrently(lambda: client.describe_mount_target_security_groups(MountTargetId=name))
            target['SecurityGroups'] = answer['SecurityGroups']
