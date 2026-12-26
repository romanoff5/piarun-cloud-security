from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .clusters import Clusters
from .snapshots import Snapshots


class DocDBPublic(Regions):
    _children = [
        (Clusters, 'clusters'),
        (Snapshots, 'snapshots'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('docdb', facade)
