"""The published permissions of the independent Azure route are those that its declared reads need, and nothing more."""
import json

from piarun.rules.azure import rules
from piarun.scan.azure.rule_profile import check_profile
from tools import azure_permissions


def test_the_published_files_are_what_the_collectors_need():
    assert azure_permissions.main([]) == 0


def test_the_role_only_reads_configuration():
    role = json.loads(azure_permissions.ROLE.read_text(encoding='utf-8'))
    assert role['Actions'] and all(action.startswith('Microsoft.') and action.endswith('/read') for action in role['Actions'])
    assert not any('*' in action for action in role['Actions']) and role['DataActions'] == []
    assert len(set(role['Actions'])) == len(role['Actions'])


def test_reads_that_a_profile_turns_on_are_not_in_the_role():
    optional = azure_permissions.arm_actions(optional=True)
    assert optional and not set(optional) & set(azure_permissions.role()['Actions'])


def test_a_stale_file_is_reported(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(azure_permissions, 'ROOT', tmp_path)
    monkeypatch.setattr(azure_permissions, 'MATRIX', tmp_path / 'matrix.md')
    monkeypatch.setattr(azure_permissions, 'ROLE', tmp_path / 'role.json')
    assert azure_permissions.main(['--write']) == 0 and azure_permissions.main([]) == 0
    (tmp_path / 'role.json').write_text('{}', encoding='utf-8')
    assert azure_permissions.main([]) == 1 and 'role.json' in capsys.readouterr().out


def test_the_profile_in_the_guide_can_be_used():
    guide = (azure_permissions.ROOT / 'docs/wiki/Azure-Authentication-and-Permissions.md').read_text(encoding='utf-8')
    profile = check_profile(json.loads(guide.partition('```json\n')[2].partition('```')[0]))
    assert len(profile.rules('2027-01-01 00:00:00+0000')) == len(rules()) + 4
