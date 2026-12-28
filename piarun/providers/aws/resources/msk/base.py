from piarun.providers.aws import Regions
from piarun.providers.aws.resources.msk.clusters import Clusters


class MSK(Regions):
    _children = [
        (Clusters, 'clusters'),
    ]

    def __init__(self, facade):
        super().__init__('msk', facade)
