from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.resources.regions import Regions

from .clusters import Clusters


class MSK(Regions):
    _children = [
        (Clusters, 'clusters'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('msk', facade)
