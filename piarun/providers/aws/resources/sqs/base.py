"""SQS: the queues of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.sqs.queues import Queues


class SQS(Regions):
    _children = [(Queues, 'queues')]

    def __init__(self, facade):
        super().__init__('sqs', facade)
