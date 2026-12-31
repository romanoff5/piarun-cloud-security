"""The opt-in Azure command: adapter selection, files, exit codes, earlier reports and exceptions, and the way back."""
import json
from pathlib import Path

import pytest

import ScoutSuite.__main__ as earlier_route
from piarun.contracts.azure import read_tenant_report
from ScoutSuite.bridge import azure_cli
from ScoutSuite.bridge.azure_cli import main
from ScoutSuite.core.findings_report import load_results
from tests.contract import adapter_current as scanner
from tests.contract.azure_bridge_harness import CLIENT, FIRST, SECOND, TENANT, source_of
from tests.contract.azure_report_cases import HTTPS, REFUSED, SECRET, STORAGE, storage, tenant_cloud
from tests.contract.other_accounts import azure_storage_account


NAME = f'azure-tenant-{TENANT}-piarun'
SECRET_ARGUMENT = 'synthetic-client-secret'
LEGACY_RULE = 'storageaccount-account-allowing-clear-text'


@pytest.fixture
def command(tmp_path):
    def run(*arguments, cloud=None, selected=(FIRST, SECOND), adapter=('--adapter', 'piarun')):
        cloud = cloud or tenant_cloud()
        identity = ('--service-principal', '--tenant', TENANT, '--client-id', CLIENT, '--client-secret', SECRET_ARGUMENT)
        scope = ('--subscriptions', *selected) if selected else ('--all-subscriptions',)
        code = main([*adapter, *identity, *scope, '--report-dir', str(tmp_path), '--no-browser', *arguments],
                    source_of(cloud).dependencies, lambda: cloud)
        assert not cloud.mistakes, cloud.mistakes
        return code
    return run


def contents(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob('*') if path.is_file()}


def results_of(folder, suffix='js'):
    return read_tenant_report(folder / f'scoutsuite-results/scoutsuite_results_{NAME}.{suffix}')


@pytest.mark.parametrize(('result_format', 'suffix'), [('json', 'js'), ('sqlite', 'db')])
def test_it_writes_a_complete_report_without_a_secret(tmp_path, command, result_format, suffix, capfd):
    assert command('--result-format', result_format, selected=(FIRST, SECOND, REFUSED)) == 200
    files = contents(tmp_path)
    assert set(files) == {f'{NAME}.html', f'scoutsuite-results/scoutsuite_results_{NAME}.{suffix}',
                          f'scoutsuite-results/scoutsuite_exceptions_{NAME}.js'}
    said = ''.join(capfd.readouterr())
    for text in (SECRET, SECRET_ARGUMENT, 'Bearer'):
        assert text not in said and not [name for name, content in files.items() if text.encode() in content]
    payload = results_of(tmp_path, suffix)
    assert payload['last_run']['run_parameters']['subscription_ids'] == [FIRST, SECOND, REFUSED]
    assert payload['last_run']['run_parameters']['engine'] == 'piarun'


def test_exit_codes_tell_declared_limits_from_failures(command):
    assert command('--services', 'storageaccounts') == 0
    assert command('--services', 'keyvault', '--force') == 0
    assert command('--services', 'keyvault', '--force', '--strict-completeness') == 201
    denied = tenant_cloud()
    denied.replies[f'/subscriptions/{FIRST}/providers/{STORAGE}'] = 403
    assert command('--services', 'storageaccounts', '--force', cloud=denied) == 200


def test_services_can_be_skipped(tmp_path, command):
    command('--services', 'storageaccounts', 'network', '--skip', 'network')
    assert results_of(tmp_path)['service_list'] == ['storageaccounts']


def test_existing_files_are_kept_without_force(tmp_path, command):
    command('--services', 'storageaccounts')
    before, unread = contents(tmp_path), tenant_cloud()
    assert command('--services', 'network', cloud=unread) == 102
    assert contents(tmp_path) == before and unread.requests == []


@pytest.mark.parametrize('flags', [
    ('--update',), ('--ruleset', 'cis-1.0.0.json'), ('--max-rate', '5'), ('--timestamp', 'x'),
    ('--serve', 'x.db'), ('--password', 'x')])
def test_a_flag_that_would_be_ignored_is_refused(tmp_path, command, flags, capsys):
    with pytest.raises(SystemExit) as stopped:
        command(*flags)
    assert stopped.value.code == 2 and 'not available with --adapter piarun' in capsys.readouterr().err
    assert contents(tmp_path) == {}


def test_an_unusable_identity_or_selection_ends_with_101(tmp_path, command):
    assert main(['--adapter', 'piarun', '--cli', '--all-subscriptions', '--report-dir', str(tmp_path)]) == 101
    assert command(selected=('not-an-id',)) == 101
    assert contents(tmp_path) == {}


def test_an_error_text_of_a_collection_is_not_shown(command, monkeypatch, capfd):
    async def fail(*_):
        raise RuntimeError(SECRET)
    monkeypatch.setattr(azure_cli.azure_report, 'assess', fail)
    assert command() == 104
    assert SECRET not in ''.join(capfd.readouterr())


def test_a_report_that_cannot_be_written_ends_with_109(tmp_path, command, monkeypatch):
    def fail(*_):
        raise OSError('full')
    monkeypatch.setattr(azure_cli.azure_report, 'write_tenant_report', fail)
    assert command() == 109
    assert not (tmp_path / f'{NAME}.html').exists()


def test_an_interruption_ends_with_130(command, monkeypatch):
    def interrupt(*_):
        raise KeyboardInterrupt
    monkeypatch.setattr(azure_cli, '_collect', interrupt)
    assert command() == 130


@pytest.mark.parametrize(('result_format', 'suffix'), [('json', 'js'), ('sqlite', 'db')])
def test_a_replay_needs_no_identity_and_keeps_exceptions(tmp_path, command, result_format, suffix):
    command('--services', 'storageaccounts', '--result-format', result_format)
    path, _ = results_of(tmp_path, suffix)['services']['storageaccounts']['findings'][HTTPS]['items']
    accepted = tmp_path / 'accepted.js'
    accepted.write_text('exceptions =\n' + json.dumps({'storageaccounts': {HTTPS: [path]}}), encoding='utf-8')
    replay = ['--adapter', 'piarun', '--cli', '--local', '--report-name', NAME, '--report-dir', str(tmp_path),
              '--result-format', result_format]

    def fail(*_):
        raise AssertionError('a replay opened a connection')
    for extra in (['--exceptions', str(accepted)], []):
        assert main([*replay, *extra], transport=fail) == 0
        finding = results_of(tmp_path, suffix)['services']['storageaccounts']['findings'][HTTPS]
        assert (finding['excepted_items'], finding['flagged_items']) == ([path], 1)
    assert main([*replay[:-1], {'json': 'sqlite', 'sqlite': 'json'}[result_format]], transport=fail) == 104


def test_an_earlier_exception_is_reused_only_for_the_rule_with_shown_equivalence(tmp_path, command):
    legacy = f'storageaccounts.subscriptions.{FIRST}.storage_accounts.'
    from ScoutSuite.providers.utils import get_non_provider_id
    known = f'{legacy}{get_non_provider_id(storage(FIRST)["id"].lower())}.https_traffic_enabled'
    entries = {'storageaccounts': {LEGACY_RULE: [known, f'{legacy}scoutid-gone.https_traffic_enabled']},
               'keyvault': {'keyvault-not-recoverable': ['keyvault.x']}}
    accepted = tmp_path / 'history.js'
    accepted.write_text('exceptions =\n' + json.dumps(entries), encoding='utf-8')
    before = accepted.read_bytes()
    command('--services', 'storageaccounts', 'keyvault', '--exceptions', str(accepted))
    payload = results_of(tmp_path)
    decided = {(one['rule'], one['entry']): (one['item'], one['reason']) for one in payload['azure_details']['exceptions']}
    item, = payload['services']['storageaccounts']['findings'][HTTPS]['excepted_items']
    assert f'/subscriptions/{FIRST}/' in item
    assert decided == {(LEGACY_RULE, known): (item, ''),
                       (LEGACY_RULE, entries['storageaccounts'][LEGACY_RULE][1]): ('', 'no_insecure_item_at_this_path'),
                       ('keyvault-not-recoverable', 'keyvault.x'): ('', 'rule_without_verified_equivalent')}
    copy = tmp_path / f'scoutsuite-results/scoutsuite_exceptions_{NAME}.js'
    assert json.loads(copy.read_text(encoding='utf-8').partition('\n')[2]) == entries and accepted.read_bytes() == before


@pytest.mark.parametrize('content', ['exceptions =\n[]', 'exceptions =\n{"storageaccounts": {"x": "y"}}', 'no'])
def test_an_unusable_exception_file_stops_before_collection(tmp_path, command, content):
    path, cloud = tmp_path / 'bad.js', tenant_cloud()
    path.write_text(content, encoding='utf-8')
    assert command('--exceptions', str(path), cloud=cloud) == 102
    assert cloud.requests == [] and set(contents(tmp_path)) == {'bad.js'}


@pytest.mark.parametrize('result_format', ['json', 'sqlite'])
def test_an_earlier_report_beside_it_stays_as_it_is(tmp_path, command, result_format):
    run = scanner.scan_azure_storage([azure_storage_account('plain', https_only=False)], tmp_path, result_format=result_format)
    path = run.results_file('js' if result_format == 'json' else 'db')
    before, expected = contents(tmp_path), run.results()
    command('--services', 'storageaccounts')
    after = contents(tmp_path)
    assert {name: after[name] for name in before} == before
    assert load_results(path)['services'] == expected['services']
    assert main(['--adapter', 'piarun', '--cli', '--local', '--report-name', 'synthetic', '--report-dir', str(tmp_path),
                 '--result-format', result_format]) == 104
    assert contents(tmp_path) == after


def test_the_earlier_route_is_the_default_and_gets_the_same_arguments(monkeypatch, command):
    seen = []

    def run():
        seen.append(earlier_route.ScoutSuiteArgumentParser().parse_args())
        return 200
    monkeypatch.setattr(earlier_route, 'run_from_cli', run)
    for adapter in ((), ('--adapter', 'compatibility')):
        assert command('--services', 'network', '--update', adapter=adapter) == 200
    assert [(args.provider, args.services, args.update, args.subscription_ids) for args in seen] == [
        ('azure', ['network'], True, [FIRST, SECOND])] * 2


def test_no_installed_command_and_no_shared_module_selects_the_route():
    root = Path(earlier_route.__file__).resolve().parents[1]
    users = [path for path in (root / 'ScoutSuite').rglob('*.py') if 'azure_cli' in path.read_text(encoding='utf-8-sig')]
    assert [path.name for path in users] == ['azure_cli.py']
    assert 'azure_cli' not in (root / 'pyproject.toml').read_text(encoding='utf-8')
