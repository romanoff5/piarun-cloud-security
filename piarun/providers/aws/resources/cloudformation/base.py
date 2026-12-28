"""CloudFormation: the stacks of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.cloudformation.stacks import Stacks


class CloudFormation(Regions):
    _children = [(Stacks, 'stacks')]

    def __init__(self, facade):
        super().__init__('cloudformation', facade)
