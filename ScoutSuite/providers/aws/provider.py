"""The AWS account of a scan or of a saved report."""
from types import SimpleNamespace

from ScoutSuite.bridge.aws_base import get_aws_account_id, get_partition_name
from ScoutSuite.bridge.aws_catalogue import menu, other_names
from ScoutSuite.bridge.aws_steps import join_services_of
from ScoutSuite.providers.aws.services import AWSServicesConfig
from ScoutSuite.providers.base.provider import BaseProvider


class AWSProvider(BaseProvider):
    """Every public attribute becomes a key of the results, except those that the report leaves out."""

    COLLECTION_SCOPE_ALIASES = dict(other_names())
    NON_INVENTORY_COUNT_KEYS = ('regions_count', 'dns_domains_count')  # Names in the DNS are no resources of AWS.

    def __init__(self, profile='default', report_dir=None, timestamp=None, services=None, skipped_services=None,
                 result_format='json', **kwargs):
        self.sg_map, self.subnet_map = {}, {}
        self.profile = self.environment = profile
        self.services_config = AWSServicesConfig
        self.provider_code, self.provider_name = 'aws', 'Amazon Web Services'
        self.result_format = result_format
        self.credentials = kwargs.get('credentials')
        saved = kwargs.get('fetch_local')
        self.partition, self.account_id = self._account(None if saved else self.credentials)
        self.services = SimpleNamespace(credentials=None) if saved else AWSServicesConfig(self.credentials)
        super().__init__(report_dir, timestamp, services, skipped_services, result_format)

    @staticmethod
    def _account(credentials):
        """Partition and ID of the account. Nothing is asked without credentials, as for a saved report."""
        session = getattr(credentials, 'session', None)
        if session:
            return get_partition_name(session), get_aws_account_id(session)
        return getattr(credentials, 'partition', 'aws'), getattr(credentials, 'account_id', 'local-account-id')

    def _load_metadata(self):
        self.metadata = menu()

    def get_report_name(self):
        return '-'.join(filter(None, ('aws', self.profile or self.account_id)))

    def preprocessing(self, ip_ranges=None, ip_ranges_name_key=None):
        """Joins the services after they were read, and before the rules run."""
        join_services_of(self, ip_ranges, ip_ranges_name_key)
