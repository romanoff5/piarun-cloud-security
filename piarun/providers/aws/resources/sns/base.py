"""SNS: the topics of every Region with their subscriptions."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.sns.topics import Topics


class SNS(Regions):
    _children = [(Topics, 'topics')]

    def __init__(self, facade):
        super().__init__('sns', facade)
