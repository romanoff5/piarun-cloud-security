from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions
from .stacks import Stacks


class CloudFormation(Regions):
    _children = [
        (Stacks, 'stacks')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('cloudformation', facade)
