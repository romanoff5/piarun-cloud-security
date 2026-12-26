from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.bridge.aws_base import Regions

from .domains import Domains


class OpenSearch(Regions):
    _children = [
        (Domains, 'domains')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('opensearch', facade)
