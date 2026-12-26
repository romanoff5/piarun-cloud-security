"""Connects the contract tests with today's scanner. The only file of this folder that may import it."""
import asyncio
import contextlib
import copy
import json
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import ScoutSuite
from ScoutSuite import __main__ as scan
from ScoutSuite.__main__ import run_async
from ScoutSuite.bridge import run as bridge
from ScoutSuite.core import utils as engine_utils
from ScoutSuite.core.findings_report import compare_results, finding_rows
from ScoutSuite.core.processingengine import ProcessingEngine
from ScoutSuite.core.ruleset import Ruleset
from ScoutSuite.core.undetermined import decide
from ScoutSuite.output.html import ScoutReport
from ScoutSuite.output.result_encoder import JavaScriptEncoder, SqlLiteEncoder
from tests.contract.aws_account import REGION
from tests.contract.aws_transport import connected


NAME = 'synthetic'
ACCOUNT = '111111111111'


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


def chosen(engine):
    """Every scan inside uses this engine, as if the command line had --engine. None: nobody chose one."""
    if engine is None:
        return contextlib.nullcontext()
    original = scan._run_impl
    return patch.object(scan, '_run_impl', lambda **options: original(**{**options, 'engine': engine}))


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


@contextlib.contextmanager
def stopwatch():
    """Yields a dictionary with the seconds for the rules, by the new and the inherited engine, and for writing the report."""
    seconds = {'evaluate': 0.0, 'inherited': 0.0, 'write': 0.0}

    def timed(function, name):
        def call(*args, **options):
            start = time.perf_counter()
            try:
                return function(*args, **options)
            finally:
                seconds[name] += time.perf_counter() - start

        return call

    with patch.object(bridge, 'evaluate', timed(bridge.evaluate, 'evaluate')), \
            patch.object(ProcessingEngine, 'run', timed(ProcessingEngine.run, 'inherited')), \
            patch.object(ScoutReport, 'save', timed(ScoutReport.save, 'write')):
        yield seconds


def read_results(path, result_format='json'):
    if result_format == 'sqlite':
        return SqlLiteEncoder().load_from_file('RESULTS', config_path=str(path))
    return JavaScriptEncoder().load_from_file('RESULTS', file_path=str(path), first_line='scoutsuite_results =')


def write_sqlite(path, results):
    """An SQLite file as the scanner writes it, but without its checks, so that a test can write an older schema."""
    SqlLiteEncoder._write(str(path), results, None, False)


def export_rows(results):
    return finding_rows(results)


def compare_reports(before, after):
    return compare_results(before, after)


def inverted_conditions():
    """Fault: every rule decides the opposite. A useful rule case has to notice it."""
    original = engine_utils.pass_conditions
    return patch.object(engine_utils, 'pass_conditions', lambda *args, **kwargs: not original(*args, **kwargs))


def answer(operator, expected, value):
    """True, False, or None if the engine cannot tell."""
    return decide(copy.deepcopy(value), operator, copy.deepcopy(expected))


def judge(folder, rule, entries, services):
    """Findings by rule ID for one rule file, its entries in a ruleset, and collected data."""
    (folder / 'findings').mkdir()
    (folder / 'findings/example.json').write_text(json.dumps(rule), encoding='utf-8')
    ruleset = folder / 'ruleset.json'
    ruleset.write_text(json.dumps({'about': 'Synthetic', 'rules': {'example.json': entries}}), encoding='utf-8')
    services = copy.deepcopy(services)
    ProcessingEngine(Ruleset(cloud_provider='aws', environment_name='synthetic', filename=str(ruleset),
                             rules_dir=[str(folder / 'findings')], account_id=ACCOUNT)).run(
        SimpleNamespace(services=services, service_list=list(services), provider_code='aws', account_id=ACCOUNT))
    return {rule_id: finding for service in services.values() for rule_id, finding in (service.get('findings') or {}).items()}
