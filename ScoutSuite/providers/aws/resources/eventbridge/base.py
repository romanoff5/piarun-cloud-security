from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .buses import Buses


class EventBridge(Regions):
    _children = [
        (Buses, 'buses'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('eventbridge', facade)
