from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .topics import Topics


class SNS(Regions):
    _children = [
        (Topics, 'topics')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('sns', facade)
