from piarun.providers.aws import Regions
from piarun.providers.aws.resources.kinesis.streams import Streams


class Kinesis(Regions):
    _children = [
        (Streams, 'streams'),
    ]

    def __init__(self, facade):
        super().__init__('kinesis', facade)
