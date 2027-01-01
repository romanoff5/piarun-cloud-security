"""The opt-in Azure command with a rule profile, and how it asks for a secret."""
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.bridge import azure_cli
from tests.contract.azure_bridge_harness import CLIENT, FIRST, TENANT, source_of
from tests.contract.azure_report_cases import tenant_cloud
from tests.pci09a_azure_command import NAME, contents, replay, results_of, runner


SHARED_KEY, DEFAULT = 'azure.storage.shared-key-allowed', 'azure.storage.non-https-transfer-allowed'
DISK = '/subscriptions/bbbbbbbb-0000-4000-8000-000000000001/resourceGroups/rg/providers/Microsoft.Compute/disks/gone'


@pytest.fixture
def command(tmp_path):
    return runner(tmp_path / 'report')


def profile_file(folder, settings, name='one'):
    path = folder / f'{name}.json'
    path.write_text(json.dumps({'format': 'piarun-azure-rule-profile', 'format_version': 1, 'name': name, 'version': '1',
                                'settings': settings}), encoding='utf-8')
    return str(path)


def strict(folder, name='one'):
    return profile_file(folder, {'infrastructure': {'blob_storage': {'disallow_shared_key': True}}}, name)


def found(folder):
    return set(results_of(folder / 'report')['services']['storageaccounts']['findings'])


def test_a_profile_adds_findings_and_a_replay_keeps_them(tmp_path, command):
    command('--services', 'storageaccounts', '--rule-profile', strict(tmp_path))
    assert {SHARED_KEY, DEFAULT} <= found(tmp_path)
    page = (tmp_path / f'report/{NAME}.html').read_text(encoding='utf-8')
    assert 'one, version 1' in page and 'disallow_shared_key' in page
    before = results_of(tmp_path / 'report')
    assert replay(tmp_path / 'report') == 0
    after = results_of(tmp_path / 'report')
    assert after['services']['storageaccounts']['findings'] == before['services']['storageaccounts']['findings']
    assert after['azure_details']['rule_profile'] == before['azure_details']['rule_profile']


def test_a_replay_changes_the_profile_only_with_force(tmp_path, command):
    command('--services', 'storageaccounts', '--rule-profile', strict(tmp_path))
    before, baseline = contents(tmp_path / 'report'), profile_file(tmp_path, {}, 'baseline')
    assert replay(tmp_path / 'report', '--rule-profile', strict(tmp_path)) == 0
    before = contents(tmp_path / 'report')
    assert replay(tmp_path / 'report', '--rule-profile', baseline) == 102
    assert contents(tmp_path / 'report') == before
    assert replay(tmp_path / 'report', '--rule-profile', baseline, '--force') == 0
    assert SHARED_KEY not in found(tmp_path) and DEFAULT in found(tmp_path)


def test_a_report_of_the_baseline_gets_a_profile_only_with_force(tmp_path, command):
    command('--services', 'storageaccounts')
    assert replay(tmp_path / 'report', '--rule-profile', strict(tmp_path)) == 102
    assert replay(tmp_path / 'report', '--rule-profile', strict(tmp_path), '--force') == 0
    assert SHARED_KEY in found(tmp_path)


def disk_profile(folder, identity, name):
    return profile_file(folder, {'infrastructure': {'compute': {'cmk_disk_ids': [identity]}}}, name)


def test_a_replay_names_the_missing_objects_of_the_present_profile_only(tmp_path, command):
    report = tmp_path / 'report'
    assert command('--services', 'virtualmachines', '--rule-profile', disk_profile(tmp_path, DISK, 'one')) == 200
    assert replay(report) == 200
    assert replay(report, '--rule-profile', disk_profile(tmp_path, DISK + '-two', 'two'), '--force') == 200
    for content in contents(report).values():
        assert b'rule_profile.cmk_disk_ids:' + DISK.encode() + b'"' not in content
    page = (report / f'{NAME}.html').read_text(encoding='utf-8')
    assert f'rule_profile.cmk_disk_ids:{DISK}-two' in page
    assert replay(report, '--rule-profile', profile_file(tmp_path, {}, 'empty'), '--force') == 0
    assert all(b'azure_profile_object' not in content for content in contents(report).values())


def test_a_missing_object_is_no_failed_read_that_keeps_an_earlier_report(tmp_path, command):
    """The last disk was deleted. Every read was answered, so the command does not end with 104."""
    arguments = ('--services', 'virtualmachines', '--rule-profile', disk_profile(tmp_path, DISK, 'one'))
    assert command(*arguments) == 200
    assert command(*arguments, '--force') == 200


def test_the_command_says_that_an_object_was_not_assessed(tmp_path, command, capfd):
    assert command('--services', 'storageaccounts', '--rule-profile', disk_profile(tmp_path, DISK, 'one')) == 0
    assert '1 objects of the rule profile were not assessed or not found' in ''.join(capfd.readouterr())


def test_a_file_that_cannot_be_used_ends_the_command_before_a_request(tmp_path, command, capfd):
    cloud = tenant_cloud()
    bad = profile_file(tmp_path, {'infrastructure': {'compute': {'cmk_disk_ids': ['SENSITIVE']}}})
    assert command('--rule-profile', bad, cloud=cloud) == 102
    assert command('--rule-profile', str(tmp_path / 'none.json'), cloud=cloud) == 102
    assert cloud.requests == [] and not (tmp_path / 'report').exists()
    assert 'SENSITIVE' not in ''.join(capfd.readouterr())


def test_the_earlier_route_refuses_a_profile(tmp_path, command):
    with pytest.raises(SystemExit) as stopped:
        command('--rule-profile', strict(tmp_path), adapter=())
    assert stopped.value.code == 2


@pytest.mark.parametrize(('terminal', 'code'), [(True, 0), (False, 101)])
def test_a_secret_that_is_not_in_the_arguments_is_asked_for_only_at_a_terminal(tmp_path, monkeypatch, terminal, code):
    cloud, asked = tenant_cloud(), []
    monkeypatch.setattr(azure_cli.sys, 'stdin', SimpleNamespace(isatty=lambda: terminal))
    monkeypatch.setattr(azure_cli.getpass, 'getpass', lambda text: asked.append(text) or 'synthetic-client-secret')
    assert azure_cli.main(['--adapter', 'piarun', '--service-principal', '--tenant', TENANT, '--client-id', CLIENT,
                           '--subscriptions', FIRST, '--services', 'storageaccounts', '--report-dir', str(tmp_path)],
                          source_of(cloud).dependencies, lambda: cloud) == code
    assert len(asked) == terminal and bool(cloud.requests) == terminal
