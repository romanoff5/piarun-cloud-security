"""Runs the opt-in Azure command over a synthetic tenant, and reads what it left in a folder."""
from piarun.contracts.azure import read_tenant_report
from ScoutSuite.bridge.azure_cli import main
from tests.contract.azure_bridge_harness import CLIENT, FIRST, SECOND, TENANT, source_of
from tests.contract.azure_report_cases import tenant_cloud


NAME = f'azure-tenant-{TENANT}-piarun'
SECRET_ARGUMENT = 'synthetic-client-secret'
IDENTITY = ('--service-principal', '--tenant', TENANT, '--client-id', CLIENT, '--client-secret', SECRET_ARGUMENT)


def runner(folder):
    def run(*arguments, cloud=None, selected=(FIRST, SECOND), adapter=('--adapter', 'piarun')):
        cloud = cloud or tenant_cloud()
        scope = ('--subscriptions', *selected) if selected else ('--all-subscriptions',)
        code = main([*adapter, *IDENTITY, *scope, '--report-dir', str(folder), '--no-browser', *arguments],
                    source_of(cloud).dependencies, lambda: cloud)
        assert not cloud.mistakes, cloud.mistakes
        return code
    return run


def replay(folder, *arguments):
    """Without a connection: one that is opened ends the test."""
    def fail(*_):
        raise AssertionError('a replay opened a connection')
    return main(['--adapter', 'piarun', '--cli', '--local', '--report-name', NAME, '--report-dir', str(folder), *arguments],
                transport=fail)


def contents(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob('*') if path.is_file()}


def results_of(folder, suffix='js'):
    return read_tenant_report(folder / f'scoutsuite-results/scoutsuite_results_{NAME}.{suffix}')
