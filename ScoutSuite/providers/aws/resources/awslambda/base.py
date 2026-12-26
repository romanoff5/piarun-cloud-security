from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .functions import Functions


class Lambdas(Regions):
    _children = [
        (Functions, 'functions')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('lambda', facade)
