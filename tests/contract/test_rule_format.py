"""The document about rule files is complete. test_operators.py and test_declared_rules.py ask the engine about each case."""
import json
import re

import pytest

from tests.contract.operator_cases import MET, NOT_MET, OPERATOR_CASES
from tests.contract.rule_file_cases import RULE, RULE_FILE_CASES
from tests.contract.rule_format import (
    ENTRY_FIELDS, MACROS, OPERATORS, RULE_OPTIONAL, RULE_REQUIRED, RULESET_FIELDS, condition_problems, rule_problems,
    ruleset_problems)
from tests.fixtures import ROOT

PROVIDERS = sorted(path.name for path in (ROOT / 'ScoutSuite/providers').iterdir() if (path / 'rules').is_dir())
DOCUMENT = (ROOT / 'docs/pci/RULE-FORMAT.md').read_text(encoding='utf-8')


def files(provider, folder):
    for path in sorted((ROOT / 'ScoutSuite/providers' / provider / 'rules' / folder).glob('*.json')):
        yield path.name, json.loads(path.read_text(encoding='utf-8'))


def test_there_are_as_many_rule_files_as_the_plan_says():
    """The plan names 769. Ticket 95 added two, ticket 35 retired one, X-98 added one, tickets 34 and 33 retired six."""
    assert sum(1 for provider in PROVIDERS for _ in files(provider, 'findings')) == 769 + 2 - 1 + 1 - 2 - 4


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
        assert problems == [], name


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
