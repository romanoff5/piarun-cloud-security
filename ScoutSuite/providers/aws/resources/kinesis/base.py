from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.resources.regions import Regions

from .streams import Streams


class Kinesis(Regions):
    _children = [
        (Streams, 'streams'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('kinesis', facade)
