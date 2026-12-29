"""The AWS services of a scan, each with its collector."""
from ScoutSuite.bridge.aws_catalogue import CLASSES, installed_class
from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.base.services import BaseServicesConfig

# Collectors of the modules resources/private_<service>, which a private installation can add. They replace the public ones.
PRIVATE = {'cognito': 'Cognito', 'docdb': 'DocDB', 'ecr': 'ECR', 'ecs': 'ECS', 'eks': 'EKS', 'guardduty': 'GuardDuty'}


def _collectors():
    """{service: the class of its collector}, in the order of the catalogue."""
    private = {service: installed_class(f'{__package__}.resources.private_{service}.base', name)
               for service, name in PRIVATE.items()}
    return {service: private.get(service) or classes.collector for service, classes in CLASSES.items()}


COLLECTORS = _collectors()


class AWSServicesConfig(BaseServicesConfig):
    """The base takes every attribute as a service, except `credentials`. So there is no other one, not even the facade."""

    def __init__(self, credentials=None, **kwargs):
        super().__init__(credentials)
        facade = AWSFacade(credentials)
        for service, collector in COLLECTORS.items():
            setattr(self, service, collector(facade))

    def _is_provider(self, provider_name):
        return provider_name == 'aws'
