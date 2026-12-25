from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.resources.regions import Regions

from .identity_pools import IdentityPools
from .user_pools import UserPools


class CognitoPublic(Regions):
    _children = [
        (UserPools, 'user_pools'),
        (IdentityPools, 'identity_pools'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('cognito', facade)
