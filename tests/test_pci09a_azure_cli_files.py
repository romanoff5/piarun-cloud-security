"""What a second review of the Azure command found: an empty report over an earlier one, locked files and their order."""
import os
import shutil
import stat

import pytest

from ScoutSuite.bridge.azure_files import staged
from tests.contract.azure_bridge_harness import FIRST, SECOND, Cloud
from tests.contract.azure_report_cases import tenant_cloud
from tests.pci09a_azure_command import NAME, contents, results_of, runner


STORAGE_ONLY = ('--services', 'storageaccounts')


@pytest.fixture
def command(tmp_path):
    return runner(tmp_path)


def _refused(status):
    cloud = tenant_cloud()
    cloud.replies.update({f'/subscriptions/{name}': status for name in (FIRST, SECOND)})
    return cloud


def _lost_after_selection(_):
    cloud = tenant_cloud()
    cloud.replies = {path: reply if path.count('/') == 2 else 401 for path, reply in cloud.replies.items()}
    return cloud


@pytest.mark.parametrize(('broken', 'status'), [
    (_refused, 403), (_refused, 404), (_refused, 500), (_lost_after_selection, None)])
def test_a_run_that_read_nothing_keeps_the_earlier_report(tmp_path, command, broken, status):
    assert command(*STORAGE_ONLY, cloud=broken(status)) == 200  # Without an earlier report, one that lists the gaps is of use.
    assert not results_of(tmp_path)['collection_status']['complete']
    command(*STORAGE_ONLY, '--force')
    before = contents(tmp_path)
    assert command(*STORAGE_ONLY, '--force', cloud=broken(status)) == 104
    assert contents(tmp_path) == before


def test_users_alone_do_not_replace_what_was_known_about_subscriptions(tmp_path, command):
    services = ('--services', 'storageaccounts', 'aad')
    user = {'/v1.0/users': [{'id': 'dddddddd-0000-4000-8000-000000000001', 'displayName': 'Synthetic'}]}
    whole, lost = tenant_cloud(), _lost_after_selection(None)
    for cloud in (whole, lost):
        cloud.replies.update(user)
    command(*services, cloud=whole)
    before = contents(tmp_path)
    assert results_of(tmp_path)['services']['aad']['user']
    assert command(*services, '--force', cloud=lost) == 104
    assert contents(tmp_path) == before


def test_role_definitions_alone_do_not_replace_a_report(tmp_path, command):
    """Azure has the same built-in definitions in every subscription."""
    services, roles = ('--services', 'storageaccounts', 'rbac'), {}
    for name in (FIRST, SECOND):
        path = f'/subscriptions/{name}/providers/Microsoft.Authorization/roleDefinitions'
        roles[path] = [{'id': f'{path}/dddddddd-0000-4000-8000-000000000001', 'name': 'dddddddd-0000-4000-8000-000000000001',
                        'type': 'Microsoft.Authorization/roleDefinitions',
                        'properties': {'roleName': 'Reader', 'type': 'BuiltInRole', 'permissions': [],
                                       'assignableScopes': ['/']}}]
    whole, lost = tenant_cloud(), _lost_after_selection(None)
    for cloud in (whole, lost):
        cloud.replies.update(roles)
    command(*services, cloud=whole)
    before = contents(tmp_path)
    assert b'BuiltInRole' in b''.join(before.values())
    assert command(*services, '--force', cloud=lost) == 104
    assert contents(tmp_path) == before


def test_an_empty_or_partly_refused_tenant_still_replaces_the_report(tmp_path, command):
    command(*STORAGE_ONLY)
    before = contents(tmp_path)
    assert command(*STORAGE_ONLY, '--force', cloud=Cloud(subscriptions=(FIRST, SECOND))) == 0
    after = contents(tmp_path)
    assert after != before
    cloud = tenant_cloud()
    cloud.replies[f'/subscriptions/{FIRST}'] = 403
    assert command(*STORAGE_ONLY, '--force', cloud=cloud) == 200
    assert contents(tmp_path) != after


def test_a_sign_in_that_answered_once_is_no_failed_sign_in(command):
    cloud = tenant_cloud()
    link = 'https://management.azure.com/subscriptions?api-version=2022-12-01&$skiptoken=next'
    cloud.replies['/subscriptions'] = {'value': [cloud.replies[f'/subscriptions/{FIRST}']], 'nextLink': link}
    cloud.replies['/subscriptions?next'] = 401
    assert command(*STORAGE_ONLY, cloud=cloud, selected=()) == 200


def _replace(folder):
    with staged(folder) as new:
        for name in ('a', 'b'):
            (new / name).write_text('new')


def _earlier(folder):
    for name in ('a', 'b'):
        (folder / name).write_text('earlier')


def _unchanged(folder, output):
    assert contents(folder) == {'a': b'earlier', 'b': b'earlier'}
    assert not list(folder.glob('.staged-*')) and 'could not be put back' not in output


@pytest.mark.parametrize('mode', [stat.S_IREAD | stat.S_IWRITE, stat.S_IREAD])
def test_a_file_that_cannot_be_replaced_changes_nothing_and_leaves_no_copy(tmp_path, monkeypatch, capsys, mode):
    """As on Windows with a file that is open or read-only: neither the replacement nor its undoing is possible."""
    _earlier(tmp_path)
    os.chmod(tmp_path / 'b', mode)
    move = os.replace

    def locked(source, target):
        if target == tmp_path / 'b':
            raise PermissionError('in use')
        return move(source, target)
    monkeypatch.setattr(os, 'replace', locked)
    try:
        with pytest.raises(PermissionError):
            _replace(tmp_path)
        _unchanged(tmp_path, ''.join(capsys.readouterr()))
    finally:
        os.chmod(tmp_path / 'b', stat.S_IREAD | stat.S_IWRITE)


def test_an_interruption_right_after_a_copy_leaves_nothing(tmp_path, monkeypatch, capsys):
    _earlier(tmp_path)
    copy = shutil.copy2

    def interrupted(source, target):
        copy(source, target)
        raise KeyboardInterrupt
    monkeypatch.setattr(shutil, 'copy2', interrupted)
    with pytest.raises(KeyboardInterrupt):
        _replace(tmp_path)
    _unchanged(tmp_path, ''.join(capsys.readouterr()))


def test_the_page_takes_its_place_last(tmp_path, command, monkeypatch):
    move, moved = os.replace, []

    def record(source, target):
        if '.staged' in str(source) and '.staged' not in str(target):
            moved.append(os.path.basename(target))
        return move(source, target)
    monkeypatch.setattr(os, 'replace', record)
    command(*STORAGE_ONLY)
    assert len(moved) == 3 and moved[-1] == f'{NAME}.html'
