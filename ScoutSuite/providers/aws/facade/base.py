"""The services of an AWS account, each with the facade that asks for its resources."""
from ScoutSuite.bridge.aws_base import AWSBaseFacade, build_region_list, get_aws_account_id, get_partition_name
from ScoutSuite.bridge.aws_catalogue import FACADES, installed_class
from ScoutSuite.bridge.aws_secrets import SECRET_DETECTOR

# Classes of the modules <service>_private, which a private installation can add. They replace the public ones.
PRIVATE = {'cognito': 'CognitoFacade', 'docdb': 'DocDBFacade', 'ecr': 'ECRFacade', 'ecs': 'ECSFacade', 'eks': 'EKSFacade',
           'guardduty': 'GuardDutyFacade'}


PRIVATE_FACADES = {service: installed_class(f'{__package__}.{service}_private', name) for service, name in PRIVATE.items()}


class AWSFacade(AWSBaseFacade):
    """Has one attribute for each facade of the catalogue."""

    def __init__(self, credentials):
        super().__init__(credentials.session)
        self.owner_id = get_aws_account_id(self.session)
        self.partition = get_partition_name(self.session)
        self.secret_detector = SECRET_DETECTOR
        for service, (facade, needs) in FACADES.items():
            private = PRIVATE_FACADES.get(service)
            setattr(self, service, private(self.session) if private
                    else facade(self.session, *(getattr(self, name) for name in needs)))

    async def build_region_list(self, service, chosen_regions=None, excluded_regions=None, partition_name='aws'):
        """The Regions of a service that the user wants and that are switched on in the account."""
        return await build_region_list(self.session, service, chosen_regions, excluded_regions, partition_name)
