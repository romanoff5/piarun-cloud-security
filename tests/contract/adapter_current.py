"""Connects the contract tests with today's scanner. The only file of this folder that may import it."""
import asyncio
import contextlib
import copy
import json
import sqlite3
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from piarun.rules import declared
from piarun.rules.answers import turned
import ScoutSuite
from ScoutSuite import __main__ as scan
from ScoutSuite.__main__ import run_async
from ScoutSuite.bridge import aws_base
from ScoutSuite.bridge.report_files import ReportFiles, load_saved_results
from ScoutSuite.core.findings_report import compare_results, finding_rows
from ScoutSuite.core.run_context import RunContext
from ScoutSuite.output.html import ScoutReport
from ScoutSuite.providers.aws.provider import AWSProvider
from tests.contract.aws_account import REGION
from tests.contract.aws_transport import connected


NAME = 'synthetic'
ACCOUNT = '111111111111'
AWS_BASE = aws_base  # What AWS modules use.


class Run:
    """One finished scan: exit code and the files it left."""

    def __init__(self, exit_code, folder):
        self.exit_code, self.folder = exit_code, Path(folder)

    def results_file(self, extension='js'):
        return next(iter((self.folder / 'scoutsuite-results').glob(f'scoutsuite_results_*.{extension}')), None)

    def results(self):
        if self.results_file():
            return json.loads(self.results_file().read_text(encoding='utf-8').partition('\n')[2])
        return ReportFiles(self.folder, NAME, 'sqlite').load_from_file('RESULTS')


def _defaults(folder):
    return {'report_name': NAME, 'report_dir': str(folder), 'no_browser': True, 'force_write': True, 'quiet': True,
            'programmatic_execution': True, 'cdn_ranges_update': False}


def _aws_options(services):
    return {'aws_access_key_id': 'synthetic', 'aws_secret_access_key': 'synthetic', 'services': list(services),
            'regions': [REGION]}


def _run(provider, folder, **options):
    ScoutSuite.ERRORS_LIST.clear()
    code = asyncio.run(run_async(provider, **{**_defaults(folder), **options}))
    ScoutSuite.ERRORS_LIST.clear()
    return Run(code, folder)


def scan_aws(account, services, folder, **options):
    """Scan a synthetic account through the public Python entry point. Wrong requests and samples fail the test."""
    with connected(account):
        run = _run('aws', folder, **{**_aws_options(services), **options})
    assert not account.mistakes, account.mistakes
    return run


def cancel_scan(account, services, folder):
    """Stop a scan while it waits for the first answers. Returns what the caller of the entry point sees."""
    async def stopped():
        running = asyncio.create_task(run_async('aws', **_aws_options(services), **_defaults(folder)))
        while not account.requests:
            await asyncio.sleep(0.01)
        running.cancel()
        return (await asyncio.gather(running, return_exceptions=True))[0]

    with connected(account):
        return asyncio.run(stopped())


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


def joined(services, selected=None, limited=False, ranges=None):
    """What a scan makes of collected services when it joins them: (provider, gaps, messages for the user).

    Services without data were not selected. ranges: a file with names of networks, and the key of the name."""
    provider = AWSProvider(fetch_local=True)
    provider.services = {name: {} for group in provider.metadata.values() for name in group if name != 'summaries'}
    provider.services.update(copy.deepcopy(services))
    provider.service_list = [name for name, data in services.items() if data] if selected is None else list(selected)
    provider.account_id, provider._regions_limited = ACCOUNT, limited
    with run_context('aws') as context:
        provider.preprocessing(*(([str(ranges[0])], ranges[1]) if ranges else ()))
        return provider, list(context.collection_issues), [error['exception'] for error in context.errors]


@contextlib.contextmanager
def run_context(provider):
    context = RunContext(provider).setup()
    try:
        yield context
    finally:
        context.cleanup()


@contextlib.contextmanager
def stopwatch():
    """Yields a dictionary with the seconds that evaluating the rules and writing the report take."""
    seconds = {'evaluate': 0.0, 'write': 0.0}

    def timed(function, name):
        def call(*args, **options):
            start = time.perf_counter()
            try:
                return function(*args, **options)
            finally:
                seconds[name] += time.perf_counter() - start

        return call

    with patch.object(scan, 'evaluate', timed(scan.evaluate, 'evaluate')), \
            patch.object(ScoutReport, 'save', timed(ScoutReport.save, 'write')):
        yield seconds


def read_results(path):
    return load_saved_results(path)


def write_sqlite(path, results):
    """An SQLite file as the scanner writes it, but without its checks, so that a test can write an older schema."""
    with contextlib.closing(sqlite3.connect(path)) as database, database:
        database.execute('CREATE TABLE "unnamed" (key TEXT PRIMARY KEY, value BLOB)')
        database.executemany('INSERT INTO unnamed VALUES (?, ?)', [(key, json.dumps(value)) for key, value in results.items()])


def export_rows(results):
    return finding_rows(results)


def compare_reports(before, after):
    return compare_results(before, after)


def inverted_conditions():
    """Fault: every rule decides the opposite. A useful rule case has to notice it."""
    original = declared.decide
    return patch.object(declared, 'decide', lambda *arguments: turned(original(*arguments)))
