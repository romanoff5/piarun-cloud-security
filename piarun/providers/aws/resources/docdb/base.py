from piarun.providers.aws import AWSBaseFacade as AWSFacade
from piarun.providers.aws import Regions

from .clusters import Clusters
from .snapshots import Snapshots


class DocDBPublic(Regions):
    _children = [
        (Clusters, 'clusters'),
        (Snapshots, 'snapshots'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('docdb', facade)
