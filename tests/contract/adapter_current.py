"""Connects the contract tests with today's scanner. The only file of this folder that may import it."""
import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import botocore.client

import ScoutSuite
from ScoutSuite.__main__ import run_async
from ScoutSuite.core import utils as engine_utils
from ScoutSuite.core.findings_report import compare_results, finding_rows
from ScoutSuite.output.result_encoder import JavaScriptEncoder, SqlLiteEncoder
from tests.contract.aws_account import REGION


NAME = 'synthetic'


class Run:
    """One finished scan: exit code and the files it left."""

    def __init__(self, exit_code, folder):
        self.exit_code, self.folder = exit_code, Path(folder)

    def results_file(self, extension='js'):
        return next(iter((self.folder / 'scoutsuite-results').glob(f'scoutsuite_results_*.{extension}')), None)

    def results(self):
        if self.results_file():
            return json.loads(self.results_file().read_text(encoding='utf-8').partition('\n')[2])
        return SqlLiteEncoder(NAME, str(self.folder)).load_from_file('RESULTS')


def _run(provider, folder, **options):
    ScoutSuite.ERRORS_LIST.clear()
    options = {'report_name': NAME, 'no_browser': True, 'force_write': True, 'quiet': True, 'programmatic_execution': True,
               'cdn_ranges_update': False, **options}
    code = asyncio.run(run_async(provider, report_dir=str(folder), **options))
    ScoutSuite.ERRORS_LIST.clear()
    return Run(code, folder)


def scan_aws(account, services, folder, **options):
    """Scan a synthetic account through the public Python entry point. Wrong requests and samples fail the test."""
    def call(client, operation, parameters):
        return copy.deepcopy(account.answer(client.meta.service_model, operation, parameters))

    with patch.object(botocore.client.BaseClient, '_make_api_call', call):
        run = _run('aws', folder, **{'aws_access_key_id': 'synthetic', 'aws_secret_access_key': 'synthetic',
                                     'services': list(services), 'regions': [REGION], **options})
    assert not account.mistakes, account.mistakes
    return run


def scan_azure_storage(accounts, folder, **options):
    """Azure with one subscription and the given storage accounts, as attributes named like in the Azure SDK."""
    from ScoutSuite.providers.azure.authentication_strategy import AzureAuthenticationStrategy, AzureCredentials
    subscription = SimpleNamespace(subscription_id='00000000-0000-0000-0000-000000000001')
    listing = Mock(**{'list.side_effect': lambda *_, **__: iter([subscription])})
    storage = Mock()
    storage.storage_accounts.list.side_effect = lambda: accounts() if callable(accounts) else copy.deepcopy(accounts)
    storage.blob_containers.list.return_value = storage.blob_services.list.return_value = []
    monitor = Mock(**{'activity_logs.list.return_value': []})
    credentials = AzureCredentials(object(), tenant_id='00000000-0000-0000-0000-000000000002')
    with patch.object(AzureAuthenticationStrategy, 'authenticate', return_value=credentials), \
            patch('ScoutSuite.providers.azure.facade.base.SubscriptionClient', return_value=Mock(subscriptions=listing)), \
            patch('ScoutSuite.providers.azure.facade.storageaccounts.StorageManagementClient', return_value=storage), \
            patch('ScoutSuite.providers.azure.facade.storageaccounts.MonitorManagementClient', return_value=monitor):
        return _run('azure', folder, **{'services': ['storageaccounts'], **options})


def scan_gcp_storage(buckets, folder, **options):
    """Google Cloud with one project and the given buckets, as attributes named like in the storage client."""
    from ScoutSuite.providers.gcp.authentication_strategy import GCPAuthenticationStrategy
    from ScoutSuite.providers.gcp.facade.base import GCPFacade

    async def projects(_):
        return [{'projectId': 'synthetic-project', 'name': 'synthetic', 'projectNumber': '1', 'lifecycleState': 'ACTIVE'}]

    async def enabled(*_):
        return True

    credentials = SimpleNamespace(default_project_id='synthetic-project', is_service_account=False)
    with patch.object(GCPAuthenticationStrategy, 'authenticate', return_value=credentials), \
            patch.object(GCPFacade, 'get_projects', projects), patch.object(GCPFacade, 'is_api_enabled', enabled), \
            patch('ScoutSuite.providers.gcp.facade.kms.kms_v1'), \
            patch('ScoutSuite.providers.gcp.facade.cloudstorage.storage.Client',
                  return_value=Mock(**{'list_buckets.return_value': buckets})):
        return _run('gcp', folder, **{'services': ['cloudstorage'], 'project_id': 'synthetic-project', **options})


def replay(folder, provider='aws', **options):
    """Evaluate a saved report again, without any provider."""
    return _run(provider, folder, fetch_local=True, **options)


def reader(result_format='json'):
    return SqlLiteEncoder if result_format == 'sqlite' else JavaScriptEncoder


def export_rows(results):
    return finding_rows(results)


def compare_reports(before, after):
    return compare_results(before, after)


def inverted_conditions():
    """Fault: every rule decides the opposite. A useful rule case has to notice it."""
    original = engine_utils.pass_conditions
    return patch.object(engine_utils, 'pass_conditions', lambda *args, **kwargs: not original(*args, **kwargs))
