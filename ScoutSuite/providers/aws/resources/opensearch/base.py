from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.resources.regions import Regions

from .domains import Domains


class OpenSearch(Regions):
    _children = [
        (Domains, 'domains')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('opensearch', facade)
