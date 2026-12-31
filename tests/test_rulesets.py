"""Which ruleset a user means, and what is wrong with it. The rules themselves are tested in tests/contract."""
import json
import shutil
from unittest.mock import patch

import pytest

from piarun.rules import DeclaredRule
from ScoutSuite.bridge.rulesets import Ruleset, rules_folder, ruleset_file
from ScoutSuite.core.policy_profiles import PolicyProfileError
from tests.fixtures import ROOT
from tests.rule_runs import ON


AWS = ROOT / 'ScoutSuite/providers/aws/rules'
EXPIRY = 'iam-password-policy-no-expiration.json'


def _written(folder, rules, **more):
    path = folder / 'mine.json'
    path.write_text(json.dumps({'about': 'mine', **more, 'rules': rules}), encoding='utf-8')
    return str(path)


@pytest.mark.parametrize('name, file', [
    (None, 'default'), ('', 'default'), ('default', 'default'), ('default.json', 'default'), ('detailed', 'detailed'),
    ('rulesets/detailed.json', 'detailed'), (str(AWS / 'rulesets/cis-foundations-7.1.0-partial.json'), 'cis-foundations-7.1.0-partial')])
def test_a_ruleset_of_the_product_has_several_names(name, file):
    ruleset = Ruleset('aws', name)
    assert ruleset.file == AWS / f'rulesets/{file}.json' and ruleset.name == file
    assert ruleset.rules and ruleset.problems == ()


@pytest.mark.parametrize('provider', sorted(path.name for path in (ROOT / 'ScoutSuite/providers').iterdir()
                                            if (path / 'rules/rulesets/default.json').is_file()))
def test_every_provider_has_rules_and_filters_of_its_own(provider):
    ruleset = Ruleset(provider)
    assert ruleset.file.is_relative_to(rules_folder(provider)) and ruleset.provider == provider
    assert ruleset.rules and all(isinstance(rule, DeclaredRule) for rule in ruleset.rules)
    if (rules_folder(provider) / 'rulesets/filters.json').is_file():
        assert [problem.rule for problem in Ruleset(provider, 'filters.json', kind='filters').problems if problem.rule] == []


def test_a_ruleset_of_the_user(tmp_path, monkeypatch):
    path = _written(tmp_path, {EXPIRY: [{**ON, 'level': 'warning'}, {**ON, 'enabled': False}]})
    ruleset = Ruleset('aws', path)
    rule, = ruleset.rules
    assert (ruleset.name, ruleset.about, rule.file, rule.level.value) == ('mine', 'mine', EXPIRY, 'warning')
    monkeypatch.chdir(tmp_path)
    assert Ruleset('aws', 'mine.json').name == 'mine'


@pytest.mark.parametrize('answer', [True, False])
def test_a_ruleset_for_the_environment_is_a_question(tmp_path, answer):
    (tmp_path / 'rulesets').mkdir()
    for name in ('default.json', 'ruleset-production.json'):
        shutil.copy(AWS / 'rulesets/default.json', tmp_path / 'rulesets' / name)
    with patch('ScoutSuite.bridge.rulesets.console.prompt_yes_no', return_value=answer) as asked:
        assert ruleset_file(tmp_path, None, 'default').name == 'default.json'
        assert ruleset_file(tmp_path, None, 'elsewhere').name == 'default.json'
        assert ruleset_file(tmp_path, 'default', 'production').name == 'default.json'
        assert not asked.called
        chosen = ruleset_file(tmp_path, None, 'production').name
    assert asked.call_count == 1 and chosen == ('ruleset-production.json' if answer else 'default.json')


def test_a_file_that_cannot_be_read_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        Ruleset('aws', 'no-such-file.json')
    (tmp_path / 'mine.json').write_text('{', encoding='utf-8')
    with pytest.raises(ValueError):
        Ruleset('aws', str(tmp_path / 'mine.json'))


def test_a_rule_that_does_not_exist_is_an_error_and_a_gap(tmp_path):
    ruleset = Ruleset('aws', _written(tmp_path, {EXPIRY: [ON], 'no-such-rule.json': [ON]}))
    with patch('ScoutSuite.bridge.rulesets.console.print_error') as said:
        ruleset.report_problems()
    assert said.call_count == 1 and 'no-such-rule.json' in said.call_args.args[0]
    assert [rule.file for rule in ruleset.rules] == [EXPIRY] and len(ruleset.gaps('one account')) == 1


def test_a_profile_is_checked_and_kept(tmp_path):
    name = 'aws-compliance-policy-2026-11.json'
    content = json.loads((AWS / 'rulesets' / name).read_text(encoding='utf-8'))
    ruleset = Ruleset('aws', name)
    assert ruleset.policy_thresholds == content['policy_thresholds'] and ruleset.control_mappings == content.get('control_mappings', {})
    assert (ruleset.profile_id, ruleset.profile_version) == (content['profile_id'], content['profile_version'])
    with pytest.raises(PolicyProfileError):
        Ruleset('aws', _written(tmp_path, **{**content, 'policy_thresholds': {'max_cloudwatch_retention_days': 0}}))


def test_detailed_has_every_rule_that_is_on_by_default():
    """X-118: whoever asks for more findings must not lose some. detailed asks about the SSH port in two rules of its own."""
    def enabled(name):
        entries = json.loads((AWS / f'rulesets/{name}.json').read_text(encoding='utf-8'))['rules']
        return {(file, str(entry.get('args'))) for file, found in entries.items() for entry in found if entry['enabled']}

    default, detailed = enabled('default'), enabled('detailed')
    ssh = ('ec2-security-group-opens-known-port-to-all', "['SSH', 'TCP', '22']")
    assert default - detailed == {(f'{ssh[0]}.json', ssh[1])}
    assert {(f'{ssh[0]}-in-use.json', ssh[1]), (f'{ssh[0]}-not-used.json', ssh[1])} <= detailed
