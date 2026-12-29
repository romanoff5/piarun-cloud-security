import os
from types import SimpleNamespace

from ScoutSuite.providers.aws.services import AWSServicesConfig
from ScoutSuite.bridge.aws_base import get_aws_account_id, get_partition_name
from ScoutSuite.bridge.aws_steps import join_services_of
from ScoutSuite.providers.base.provider import BaseProvider


class AWSProvider(BaseProvider):
    """
    Implements provider for AWS
    """

    COLLECTION_SCOPE_ALIASES = {
        'lambda': 'awslambda',
        'apigatewayv2': 'apigateway',
        'kafka': 'msk',
        'cognito-idp': 'cognito',
        'cognito-identity': 'cognito',
        'events': 'eventbridge',
        'macie2': 'macie',
        'network-firewall': 'networkfirewall',
        'bedrock-agent': 'bedrock',
        'route53domains': 'route53',
        's3control': 's3',
    }
    # RC9: DNS observations of the account's domains are not AWS resources.
    NON_INVENTORY_COUNT_KEYS = ('regions_count', 'dns_domains_count')

    def __init__(self, profile='default', report_dir=None, timestamp=None, services=None, skipped_services=None,
                 result_format='json', **kwargs):
        services = [] if services is None else services
        skipped_services = [] if skipped_services is None else skipped_services

        self.metadata_path = '%s/metadata.json' % os.path.split(os.path.abspath(__file__))[0]

        self.sg_map = {}
        self.subnet_map = {}

        self.profile = profile
        self.services_config = AWSServicesConfig

        self.provider_code = 'aws'
        self.provider_name = 'Amazon Web Services'
        self.environment = self.profile
        self.result_format = result_format

        self.credentials = kwargs.get('credentials')

        # AWS local replay must never instantiate a live AWS facade/SDK client.
        if kwargs.get('fetch_local', False):
            self.partition = 'aws'
            self.account_id = 'local-account-id'
            # BaseProvider respects a pre-populated `services` attribute.
            self.services = SimpleNamespace(credentials=None)
        elif self.credentials and hasattr(self.credentials, 'session'):
            self.partition = get_partition_name(self.credentials.session)
            self.account_id = get_aws_account_id(self.credentials.session)
        else:
            # Preserve legacy constructor defaults for non-local use.
            self.partition = getattr(self.credentials, 'partition', 'aws') if self.credentials else 'aws'
            self.account_id = getattr(self.credentials, 'account_id', 'local-account-id') if self.credentials else 'local-account-id'

        super().__init__(report_dir, timestamp,
                                          services, skipped_services, result_format)
        # All integrated M10 services participate in standard AWS scans.
        # BaseProvider applies --services/--skip-services consistently.

    def get_report_name(self):
        """
        Returns the name of the report using the provider's configuration
        """
        if self.profile:
            return f'aws-{self.profile}'
        elif self.account_id:
            return f'aws-{self.account_id}'
        else:
            return 'aws'

    def preprocessing(self, ip_ranges=None, ip_ranges_name_key=None):
        """Join the services. ip_ranges: files with names of networks, ip_ranges_name_key: the key of the name in them."""
        join_services_of(self, ip_ranges, ip_ranges_name_key)
