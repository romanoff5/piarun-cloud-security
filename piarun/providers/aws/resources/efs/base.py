"""EFS: the file systems of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.efs.file_systems import FileSystems


class EFS(Regions):
    _children = [(FileSystems, 'filesystems')]

    def __init__(self, facade):
        super().__init__('efs', facade)
