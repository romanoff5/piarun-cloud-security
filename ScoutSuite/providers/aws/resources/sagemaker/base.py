from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .notebooks import Notebooks
from .domains import Domains
from .models import Models


class SageMaker(Regions):
    _children = [
        (Notebooks, 'notebooks'),
        (Domains, 'domains'),
        (Models, 'models'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('sagemaker', facade)
