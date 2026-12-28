"""Secrets Manager: what is known about the secrets of every Region, never their values."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.secretsmanager.secret_metadata import Secrets


class SecretsManager(Regions):
    _children = [(Secrets, 'secrets')]

    def __init__(self, facade):
        super().__init__('secretsmanager', facade)
