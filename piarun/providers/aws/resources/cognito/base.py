from piarun.providers.aws import AWSBaseFacade as AWSFacade
from piarun.providers.aws import Regions

from .identity_pools import IdentityPools
from .user_pools import UserPools


class CognitoPublic(Regions):
    _children = [
        (UserPools, 'user_pools'),
        (IdentityPools, 'identity_pools'),
    ]

    def __init__(self, facade: AWSFacade):
        super().__init__('cognito', facade)
