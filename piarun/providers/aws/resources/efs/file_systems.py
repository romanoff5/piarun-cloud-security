"""The EFS file systems of a Region."""
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


class FileSystems(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.efs.get_file_systems(self.region), self._parse_file_system)

    def _parse_file_system(self, raw_file_system):
        file_system = renamed(raw_file_system, name='Name', tags='Tags')
        key = file_system.pop('FileSystemId')
        file_system['arn'] = self._arn('elasticfilesystem', raw_file_system.get('OwnerId'), 'file-system', key)
        return key, file_system
