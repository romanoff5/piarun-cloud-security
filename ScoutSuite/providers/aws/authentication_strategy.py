"""Signing in to AWS for the scanner. How it is done is in piarun/providers/aws/sign_in.py."""
from ScoutSuite import __version__
from ScoutSuite.bridge.aws_base import Product, signed_in_session
from ScoutSuite.providers.base.authentication_strategy import AuthenticationException, AuthenticationStrategy
from ScoutSuite.utils import get_user_agent


class AWSCredentials:
    """The session of an account that AWS has accepted."""

    def __init__(self, session):
        self.session = session


class AWSAuthenticationStrategy(AuthenticationStrategy):
    """Uses a profile, access keys, or what the SDK finds, in this order."""

    def authenticate(self, profile=None, aws_access_key_id=None, aws_secret_access_key=None, aws_session_token=None, **kwargs):
        """Options of other providers are in kwargs and are ignored."""
        product = Product('Piarun Cloud Security', __version__, get_user_agent())
        try:
            session = signed_in_session(product, profile, aws_access_key_id, aws_secret_access_key, aws_session_token)
        except Exception as error:
            raise AuthenticationException(error) from error
        return AWSCredentials(session)
