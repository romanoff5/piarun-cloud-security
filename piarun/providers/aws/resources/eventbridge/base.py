from piarun.providers.aws import Regions
from piarun.providers.aws.resources.eventbridge.buses import Buses


class EventBridge(Regions):
    _children = [
        (Buses, 'buses'),
    ]

    def __init__(self, facade):
        super().__init__('eventbridge', facade)
