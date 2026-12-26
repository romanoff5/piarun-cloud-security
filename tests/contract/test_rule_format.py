"""The document about rule files is complete, and today's engine answers as it says. Exceptions are known disagreements."""
import json
import re

import pytest

from tests.contract import adapter_current as engine
from tests.contract.operator_cases import MET, NOT_MET, OPERATOR_CASES, UNKNOWN, VARIES
from tests.contract.rule_file_cases import RULE, RULE_FILE_CASES, SERVICES
from tests.contract.rule_format import (
    ENTRY_FIELDS, MACROS, OPERATORS, RULE_OPTIONAL, RULE_REQUIRED, RULESET_FIELDS, condition_problems, rule_problems,
    ruleset_problems)
from tests.fixtures import ROOT

PROVIDERS = sorted(path.name for path in (ROOT / 'ScoutSuite/providers').iterdir() if (path / 'rules').is_dir())
DOCUMENT = (ROOT / 'docs/pci/RULE-FORMAT.md').read_text(encoding='utf-8')
WORDS = {True: MET, False: NOT_MET, None: UNKNOWN}
# X-25: rulesets whose entries are never evaluated. Number of messages.
KNOWN_RULESET_PROBLEMS = {('gcp', 'cis-1.1.0.json'): 2}


def files(provider, folder):
    for path in sorted((ROOT / 'ScoutSuite/providers' / provider / 'rules' / folder).glob('*.json')):
        yield path.name, json.loads(path.read_text(encoding='utf-8'))


def test_there_are_as_many_rule_files_as_the_plan_says():
    """The plan names 769. Ticket 95 added two for open SSH, in use and not used."""
    assert sum(1 for provider in PROVIDERS for _ in files(provider, 'findings')) == 769 + 2


@pytest.mark.parametrize('provider', PROVIDERS)
def test_every_word_of_the_rule_files_is_explained(provider):
    found = {name: problems for folder in ('findings', 'filters') for name, rule in files(provider, folder)
             if (problems := list(rule_problems(rule)))}
    found |= {name: problems for name, part in files(provider, 'conditions')
              if (problems := list(condition_problems(part['conditions'])))}
    assert found == {}


@pytest.mark.parametrize('provider', PROVIDERS)
def test_every_ruleset_names_rules_that_exist(provider):
    names = {folder: {name for name, _ in files(provider, folder)} for folder in ('findings', 'filters')}
    for name, ruleset in files(provider, 'rulesets'):
        problems = list(ruleset_problems(ruleset, names['filters' if name == 'filters.json' else 'findings']))
        assert len(problems) == KNOWN_RULESET_PROBLEMS.get((provider, name), 0), problems


def test_the_document_names_every_word():
    explained = set(re.findall(r'`([^`]+)`', DOCUMENT))
    words = {*OPERATORS, *RULE_REQUIRED, *RULE_OPTIONAL, *RULESET_FIELDS, *ENTRY_FIELDS,
             *(macro.rstrip('(') for macro in MACROS)}
    assert {word for word in words if not any(word in text for text in explained)} == set()


def test_every_operator_has_the_answers_that_matter():
    answers = {}
    for case in OPERATOR_CASES:
        answers.setdefault(case.operator, {})[repr(case.value)] = case.outcome
    for operator, outcomes in answers.items():
        assert 'None' in outcomes, f'{operator}: no case without a value'
        assert {MET, NOT_MET} <= set(outcomes.values()), operator


@pytest.mark.parametrize('case', OPERATOR_CASES, ids=lambda case: f'{case.operator}-{case.value!r}'[:60])
def test_an_operator_today(case):
    assert bool(case.disagreement) is (case.outcome != case.today)
    if case.today != VARIES:
        assert WORDS[engine.answer(case.operator, case.expected, case.value)] == case.today


@pytest.mark.parametrize('case', RULE_FILE_CASES, ids=lambda case: case.name)
def test_a_rule_file_today(case, tmp_path):
    findings = engine.judge(tmp_path, {**RULE, **case.rule}, case.entries, SERVICES)
    expected = case.today or case.findings
    assert set(findings) == set(expected)
    for rule_id, values in expected.items():
        found = {'undetermined_items': [], **findings[rule_id]}
        assert {name: found.get(name) for name in values} == values


def test_each_disagreement_is_in_the_list():
    listed = (ROOT / 'docs/pci/PCI-02/DISAGREEMENTS.md').read_text(encoding='utf-8')
    for case in (*OPERATOR_CASES, *RULE_FILE_CASES):
        assert not case.disagreement or f'| {case.disagreement} |' in listed


@pytest.mark.parametrize('rule, problem', [
    ({**RULE, 'colour': 'red'}, 'unknown field colour'), ({**RULE, 'path': 7}, 'path is not a str'),
    ({**RULE, 'conditions': ['and', ['a', 'resembles', 'b']]}, 'unknown operator resembles'),
    ({**RULE, 'conditions': ['a', 'true']}, "a condition has a path, an operator and a value: ['a', 'true']"),
    ({**RULE, 'conditions': ['and', ['a', 'equal', '_NEW_(x)']]}, 'unknown macro _NEW_(')])
def test_an_unknown_word_is_found(rule, problem):
    assert list(rule_problems(rule)) == [problem]
