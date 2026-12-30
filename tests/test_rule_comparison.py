"""The comparison of two versions of the rule files notices each kind of change, and nothing else (tools/compare_rules.py)."""
import json
import shutil

import pytest

from tests.contract.declared import PRODUCT
from tests.contract.rule_inventories import _candidates
from tests.rule_comparison import approved, outcomes, versions
from tests.rule_comparison.everything import UNDECIDED, compare_folders
from tests.rule_comparison.versions import Difference


RULES = PRODUCT / 'providers/aws/rules'
TLS = 'findings/elbv2-listener-allowing-cleartext.json'
LENGTH, WORLD = 'findings/iam-password-policy-minimum-length.json', 'findings/sns-topic-world-policy.json'
DEFAULT = 'rulesets/default.json'


@pytest.fixture
def changed(tmp_path):
    """Compares the rules of the product with a copy in which change(content of a file) was called."""
    folder = tmp_path / 'rules'
    shutil.copytree(RULES, folder)

    def compared(accounts=(), **changes):
        for name, change in changes['files'].items():
            path = folder / name
            content = json.loads(path.read_text(encoding='utf-8'))
            change(content)
            path.write_text(json.dumps(content), encoding='utf-8')
        return compare_folders(RULES, folder, accounts)

    compared.folder = folder
    return compared


def kinds(result):
    return {one.kind for one in result.differences}


def _entry(content, name, **values):
    content['rules'][name.split('/')[1]][0].update(values)


def _new_texts(content):
    content.update(description='A new title', rationale='<b>New</b>', remediation='New', references=['https://docs.aws.amazon.com/'])


def test_new_texts_are_no_difference(changed):
    result = changed(files={TLS: _new_texts, WORLD: _new_texts}, accounts=('edge-bad',))
    assert result.differences == [] and len(result.compared) > 2


def test_the_same_rules_are_not_judged(changed):
    result = changed(files={})
    assert (result.differences, result.compared) == ([], [])


@pytest.mark.parametrize('name, change, expected', [
    pytest.param(DEFAULT, lambda content: _entry(content, TLS, level='warning'), {versions.RULESET}, id='level'),
    pytest.param(DEFAULT, lambda content: _entry(content, TLS, enabled=False), {versions.RULESET}, id='enabled'),
    pytest.param(DEFAULT, lambda content: content.update(profile_version='2'), {versions.RULESET}, id='profile'),
    pytest.param(DEFAULT, lambda content: _entry(content, LENGTH, args=['99']), {versions.RULESET}, id='argument'),
    pytest.param(TLS, lambda content: content.update(display_path='elbv2.regions.id'), {versions.SETTING}, id='display path'),
    pytest.param(TLS, lambda content: content['evidence']['fields'].popitem(), {versions.SETTING}, id='evidence field'),
    pytest.param(TLS, lambda content: content.update(evidence_policy='other'), {versions.SETTING}, id='evidence policy'),
    pytest.param(TLS, lambda content: content.update(key='another-id'), {versions.GONE, versions.NEW}, id='rule ID'),
    pytest.param(TLS, lambda content: content.update(id_suffix='Port'), {versions.SETTING, outcomes.EXCEPTED}, id='item name'),
    pytest.param(TLS, lambda content: content.update(conditions=['not', content['conditions']]),
                 {outcomes.LOST, outcomes.FOUND, outcomes.EXCEPTED}, id='outcome'),
    pytest.param('conditions/security-group-opens-all-ports.json', lambda content: content.update(
        conditions=['not', content['conditions']]), {outcomes.LOST}, id='included condition'),
    pytest.param('filters/s3-bucket-website-enabled.json', lambda content: content.update(conditions=['not', content['conditions']]),
                 {outcomes.LOST}, id='display filter'),
])
def test_a_deliberate_change_is_noticed(changed, name, change, expected):
    assert expected <= kinds(changed(files={name: change}))


def test_a_lost_rule_is_noticed(changed):
    (changed.folder / TLS).unlink()
    assert versions.GONE in kinds(changed(files={}))


def test_the_resources_of_synthetic_scans_are_judged_too(changed):
    result = changed(accounts=('edge-bad', 'edge-good'), files={TLS: lambda content: content.update(
        conditions=['and', content['conditions'], ['name', 'notNull', '']])})
    assert any(one.case.startswith('edge-') for one in result.differences)


def test_the_kind_says_what_it_means_for_a_report():
    secure, insecure, unknown = outcomes.SECURE, outcomes.INSECURE, outcomes.UNKNOWN
    said = {(insecure, secure): outcomes.LOST, (insecure, outcomes.NOTHING): outcomes.LOST, (insecure, unknown): outcomes.BLURRED,
            (unknown, secure): outcomes.HIDDEN, (unknown, outcomes.NOTHING): outcomes.HIDDEN, (secure, insecure): outcomes.FOUND,
            (unknown, insecure): outcomes.FOUND, (secure, unknown): outcomes.UNSURE, (secure, outcomes.NOTHING): outcomes.OTHER}
    assert {pair: outcomes.kind_of(*pair) for pair in said} == said


ONE = Difference(outcomes.LOST, 'rule', 'case', 'item', 'insecure', 'secure')


def _approved(*differences, **changes):
    return {**approved.entry(ONE.rule, ONE.kind, differences or (ONE,)), 'reason': 'why', 'decision': 'E-68', **changes}


@pytest.mark.parametrize('differences, entries, message', [
    ([], [], None), ([ONE], [_approved()], None),
    ([ONE], [], 'not approved'), ([ONE, ONE._replace(case='other')], [_approved()], 'other differences'),
    ([ONE], [_approved(reason='')], 'with a reason'), ([], [_approved()], 'no such difference'),
    ([ONE], [_approved(), _approved()], 'two entries')])
def test_only_the_approved_differences_pass(differences, entries, message):
    found = approved.problems(differences, entries)
    assert found == [] if message is None else any(message in one for one in found)


def test_the_list_and_the_undecided_rules_have_reasons():
    assert all(one['reason'] and one['decision'] for one in approved.read())
    assert all(reason for _, reason in UNDECIDED.values())


def test_the_generator_finds_a_text_for_a_pattern_with_an_optional_group():
    """Without one, no data would show that a rule with this pattern finds anything."""
    assert '*' in _candidates('(.*/)?\\*$')
