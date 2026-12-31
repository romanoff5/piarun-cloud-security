"""What an independent review of the Azure command found: failed sign-in, earlier files after a failure, and ignored flags."""
import json
import os

import pytest

from ScoutSuite.bridge import azure_files, azure_report
from tests.contract.azure_bridge_harness import FIRST, SECOND
from tests.contract.azure_report_cases import HTTPS, tenant_cloud
from tests.pci09a_azure_command import IDENTITY, NAME, contents, replay, results_of, runner


EXCEPTIONS = f'scoutsuite-results/scoutsuite_exceptions_{NAME}.js'
STORAGE_ONLY = ('--services', 'storageaccounts')


@pytest.fixture
def command(tmp_path):
    return runner(tmp_path)


def exceptions(folder, name, path):
    file = folder / name
    file.write_text('exceptions =\n' + json.dumps({'storageaccounts': {HTTPS: [path]}}), encoding='utf-8')
    return str(file)


def without_token(cloud):
    def refuse(_):
        raise RuntimeError('synthetic')
    cloud.credential = refuse
    return cloud


def with_refused_token(cloud):
    cloud.replies = dict.fromkeys(cloud.replies, 401)
    return cloud


@pytest.mark.parametrize('broken', [without_token, with_refused_token])
@pytest.mark.parametrize('flags', [(), ('--strict-completeness',)])
def test_a_failed_sign_in_ends_with_101_and_keeps_the_earlier_report(tmp_path, command, broken, flags):
    assert command(*flags, cloud=broken(tenant_cloud())) == 101
    assert contents(tmp_path) == {}
    command(*STORAGE_ONLY)
    before = contents(tmp_path)
    assert command('--force', *flags, cloud=broken(tenant_cloud())) == 101
    assert contents(tmp_path) == before


@pytest.mark.parametrize('answers', [(403, 403), (401, 403)])
def test_a_refused_subscription_is_no_failed_sign_in(tmp_path, command, answers):
    cloud = tenant_cloud()
    cloud.replies.update(zip((f'/subscriptions/{FIRST}', f'/subscriptions/{SECOND}'), answers))
    assert command(*STORAGE_ONLY, cloud=cloud) == 200
    assert not results_of(tmp_path)['collection_status']['complete']


def test_a_replay_replaces_other_exceptions_only_with_force(tmp_path, command):
    first, second = (exceptions(tmp_path, f'{name}.js', name) for name in ('first', 'second'))
    command(*STORAGE_ONLY, '--exceptions', first)
    before = contents(tmp_path)
    assert replay(tmp_path, '--exceptions', second) == 102
    assert contents(tmp_path) == before
    assert replay(tmp_path, '--exceptions', first) == 0
    assert replay(tmp_path, '--exceptions', second, '--force') == 0
    assert b'second' in contents(tmp_path)[EXCEPTIONS]


@pytest.mark.parametrize('failing', ['write_tenant_report', 'AzurePage'])
def test_a_report_that_cannot_be_written_leaves_every_earlier_file(tmp_path, command, monkeypatch, failing):
    accepted = exceptions(tmp_path, 'new.js', 'new')

    def fail(*_):
        raise OSError('full')
    for flags in ((), ('--force',)):
        before = contents(tmp_path)
        with monkeypatch.context() as patched:
            patched.setattr(azure_report, failing, fail)
            assert command(*STORAGE_ONLY, '--exceptions', accepted, *flags) == 109
        assert contents(tmp_path) == before
        command(*STORAGE_ONLY)  # The first failure left nothing that stops this run.
        assert set(before) < set(contents(tmp_path)) or before == contents(tmp_path)


@pytest.mark.parametrize('first_run', [True, False])
@pytest.mark.parametrize('number', [1, 2, 3])
def test_a_failure_while_files_take_their_places_is_undone(tmp_path, command, monkeypatch, number, first_run):
    if not first_run:
        command(*STORAGE_ONLY)
    before, move, moved = contents(tmp_path), os.replace, []

    def fail(source, target):
        if '.staged' in str(source) and '.staged' not in str(target):
            moved.append(target)
            if len(moved) == number:
                raise PermissionError('in use')
        return move(source, target)
    monkeypatch.setattr(os, 'replace', fail)
    assert command('--services', 'network', '--force', '--exceptions', exceptions(tmp_path.parent, 'x.js', 'x')) == 109
    assert len(moved) >= number and contents(tmp_path) == before
    assert not list(tmp_path.glob('.staged-*'))


def test_what_cannot_be_put_back_is_kept_and_named(tmp_path, monkeypatch, capsys):
    """The first file takes its place. After that, every replacement fails, also the one that would undo it."""
    move, moved = os.replace, []

    def once(source, target):
        moved.append(target)
        if len(moved) > 1:
            raise PermissionError('in use')
        return move(source, target)
    for name in ('a', 'b'):
        (tmp_path / name).write_text('earlier')
    with pytest.raises(PermissionError), azure_files.staged(tmp_path) as folder:
        for name in ('a', 'b'):
            (folder / name).write_text('new')
        monkeypatch.setattr(os, 'replace', once)
    copy, = tmp_path.glob('.staged-*/earlier/*')
    assert (copy.name, copy.read_text()) == ('a', 'earlier')
    assert str(copy.parent) in ''.join(capsys.readouterr())


@pytest.mark.parametrize('flags', [
    ('--services', 'network'), ('--skip', 'network'), ('--subscriptions', FIRST), ('--all-subscriptions',),
    IDENTITY[3:5], IDENTITY[5:7]])
def test_a_replay_refuses_flags_that_select_or_sign_in(tmp_path, command, flags, capsys):
    command(*STORAGE_ONLY)
    before = contents(tmp_path)
    with pytest.raises(SystemExit) as stopped:
        replay(tmp_path, *flags)
    assert stopped.value.code == 2 and 'not available with --local' in capsys.readouterr().err
    assert contents(tmp_path) == before


@pytest.mark.parametrize('flags', [
    ('--services', 'storage'), ('--skip', 'storage'), ('--services', 'network', '--skip', 'network')])
def test_a_service_that_does_not_exist_is_refused(tmp_path, command, flags, capsys):
    cloud = tenant_cloud()
    with pytest.raises(SystemExit) as stopped:
        command(*flags, cloud=cloud)
    assert stopped.value.code == 2 and 'service' in capsys.readouterr().err
    assert cloud.requests == [] and contents(tmp_path) == {}
