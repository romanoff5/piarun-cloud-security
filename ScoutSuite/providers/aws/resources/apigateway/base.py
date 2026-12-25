from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.resources.regions import Regions

from .apis import Apis
from .domains import Domains


class APIGateway(Regions):
    _children = [
        (Apis, 'apis'),
        (Domains, 'domains')
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('apigateway', facade)
