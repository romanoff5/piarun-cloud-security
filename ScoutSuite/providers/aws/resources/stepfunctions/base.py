from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .state_machines import StateMachines


class StepFunctions(Regions):
    _children = [
        (StateMachines, 'state_machines'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('stepfunctions', facade)
