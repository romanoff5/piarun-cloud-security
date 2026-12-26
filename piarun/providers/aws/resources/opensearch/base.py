from piarun.providers.aws import AWSBaseFacade as AWSFacade
from piarun.providers.aws import Regions

from .domains import Domains


class OpenSearch(Regions):
    _children = [
        (Domains, 'domains')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('opensearch', facade)
