"""Rule files and rulesets are input from outside: hostile and wrong ones are named, and none looks like a passed rule."""
import json
from pathlib import Path

import pytest

from piarun.model import FindingStatus, Gap, GapStatus, Level, Outcome
from piarun.rules import RuleError, RuleFolder, RuleLimits
from tests.contract.declared import evaluate, inventory_of, paths, reader_of, ruleset_of
from tests.contract.model_samples import ACCOUNT
from tests.contract.rule_file_cases import RULE, SERVICES


SECRET = 'synthetic-outside'
THINGS = inventory_of(SERVICES)
CLEAN = {'conditions': ['and', ['svc.things.id.size', 'equal', '7']]}  # Without a fault, nothing is found with this one.


def nested(depth, leaf='x'):
    return '[' * depth + json.dumps(leaf) + ']' * depth


WRONG_RULES = {
    'no JSON': ('{"path": ', 'no JSON at line 1'), 'a list': ([RULE], 'is no object'), 'nothing': ({}, 'is no JSON object'),
    'too deep': (nested(200), 'too many levels'), 'deeper than the stack': (nested(200_000), 'too many levels'),
    'infinite': ('{"path": 1e999}', 'a number is too large'), 'not a number': ('{"path": NaN}', 'NaN is not JSON'),
    'huge': ('{"path": ' + '9' * 5000 + '}', 'Exceeds the limit'),
    'path of a wrong type': ({**RULE, 'path': 7}, 'needs path'), 'no path': ({**RULE, 'path': ''}, 'a path has an empty name'),
    'an empty name': ({**RULE, 'path': 'svc..id'}, 'a path has an empty name'),
    'a value in the path': ({**RULE, 'path': 'svc._GET_VALUE_AT_(this)'}, 'the path of a rule cannot have'),
    'an open bracket': ({**RULE, 'conditions': ['_GET_VALUE_AT_(a', 'null', '']}, 'a bracket of'),
    'many brackets': ({**RULE, 'conditions': ['_GET_VALUE_AT_(' * 100 + ')' * 100, 'null', '']}, 'nested too deeply'),
    'no conditions': ({**RULE, 'conditions': None}, 'needs conditions'),
    'conditions of a wrong type': ({**RULE, 'conditions': 'and'}, 'needs conditions'),
    'a condition of a wrong type': ({**RULE, 'conditions': ['and', 7]}, 'a condition is not a list'),
    'a short condition': ({**RULE, 'conditions': ['a', 'true']}, 'a condition needs a path, an operator and a value'),
    'an operator of a wrong type': ({**RULE, 'conditions': ['a', 7, '']}, 'a condition needs a path'),
    'a path of a wrong type': ({**RULE, 'conditions': [{}, 'true', '']}, 'neither a path nor a word'),
    'an empty or': ({**RULE, 'conditions': ['or']}, '"or" with 0 conditions'),
    'two in not': ({**RULE, 'conditions': ['not', [], []]}, '"not" with 2 conditions'),
    'too many': ({**RULE, 'conditions': ['and', *[['a', 'true', '']] * 10_001]}, 'more than 10000 conditions'),
    'outside': ({**RULE, 'conditions': ['_INCLUDE_(../outside.json)', '', '']}, 'there is no such file'),
    'no file': ({**RULE, 'conditions': ['_INCLUDE_(conditions/none.json)', '', '']}, 'there is no such file'),
    'a circle': ({**RULE, 'conditions': ['_INCLUDE_(conditions/circle.json)', '', '']}, 'too deeply'),
    'no conditions in it': ({**RULE, 'conditions': ['_INCLUDE_(conditions/empty.json)', '', '']}, 'has no conditions'),
    'names without values': ({**RULE, 'conditions': ['_INCLUDE_(conditions/part.json)', ['_X_'], []]},
                             'one value for each name'),
    'ranges outside': ({**RULE, 'conditions': ['a', 'inSubnets', '_IP_RANGES_FROM_FILE_(../outside.json, [])']},
                       'no such file'),
    'ranges without JSON': ({**RULE, 'conditions': ['a', 'inSubnets', '_IP_RANGES_FROM_FILE_(ranges.json, [)']},
                            'are no JSON'),
}
FILES = {'conditions/circle.json': {'conditions': ['_INCLUDE_(conditions/circle.json)', '', '']}, 'conditions/empty.json': {},
         'conditions/part.json': {'conditions': ['_X_.on', 'false', '']}}


@pytest.mark.parametrize('name', WRONG_RULES)
def test_a_wrong_rule_is_named_and_not_passed(tmp_path, name):
    content, message = WRONG_RULES[name]
    (tmp_path / 'outside.json').write_text(json.dumps({'conditions': [], 'secret': SECRET}), encoding='utf-8')
    ruleset = ruleset_of(tmp_path / 'rules', content if content != {} else '7', **FILES)
    problem = next(found for found in ruleset.problems if message in found.message or name == 'nothing')
    assert problem.file and SECRET not in str(ruleset)
    if ruleset.rules:
        found, = evaluate(ruleset, THINGS).values()
        assert (found.status, found.rule_id, found.items) == (FindingStatus.INCOMPLETE, 'example', ())
        assert found.gaps == (Gap(found.gaps[0].place, GapStatus.FAILED, 'RuleNotEvaluated', 'example'),)
    else:
        assert problem.rule == 'example' and ruleset.gaps(ACCOUNT) == (
            Gap(ACCOUNT, GapStatus.FAILED, 'RuleNotEvaluated', 'example'),)


def test_a_wrong_rule_does_not_disturb_the_others(tmp_path):
    reader = reader_of(tmp_path, {
        'findings/good.json': RULE, 'findings/bad.json': '{', 'findings/worse.json': {**RULE, 'conditions': [7]}})
    names = ('bad.json', 'good.json', 'worse.json', 'none.json')
    ruleset = reader.read({'rules': {name: [{'level': 'danger'}] for name in names}}, 'own')
    found = evaluate(ruleset, THINGS)
    assert {name: finding.status.value for name, finding in found.items()} == {'good': 'flagged', 'worse': 'incomplete'}
    assert {gap.operation for gap in ruleset.gaps(ACCOUNT)} == {'bad', 'none'}


@pytest.mark.parametrize('field, value, message', [
    ('colour', 'red', "unknown field 'colour'"),
    ('rationale', 7, 'rationale has a wrong type'),
    ('references', ['a', 7], 'references has a wrong type')])
def test_an_unknown_field_prevents_a_clean_result_only(tmp_path, field, value, message):
    clean, flagged = (evaluate(ruleset_of(tmp_path / name, {**rule, field: value}), THINGS)['example']
                      for name, rule in (('clean', CLEAN), ('flagged', {'conditions': ['on', 'false', '']})))
    assert clean.status is FindingStatus.INCOMPLETE and clean.numbers.unknown == 3
    assert clean.items[0].evidence.values['why unknown'] == message and flagged.numbers.flagged == 1
    assert [found.message for found in ruleset_of(tmp_path / 'again', {field: value}).problems] == [message]


def test_an_unknown_operator_is_named_with_its_file(tmp_path):
    ruleset = ruleset_of(tmp_path, {'conditions': ['or', ['on', 'nosuch', ''], ['on', 'false', '']]})
    problem, = ruleset.problems
    assert (problem.file, problem.message) == ('findings/example.json', "unknown operator 'nosuch'")
    assert evaluate(ruleset, THINGS)['example'].numbers[:4] == (3, 1, 0, 2)


def test_included_conditions_and_what_replaces_their_names(tmp_path):
    files = {'conditions/part.json': {'conditions': ['or', ['_X_.on', 'false', ''], ['_X_.size', 'equal', '_ARG_0_']]},
             'conditions/outer.json': {'conditions': ['_INCLUDE_(conditions/part.json)', ['_X_'], ['_Y_']]}}
    rule = {'conditions': ['and', ['_INCLUDE_(conditions/outer.json)', ['_Y_'], ['svc.things.id']]]}
    ruleset = ruleset_of(tmp_path, rule, [{'enabled': True, 'level': 'warning', 'args': ['2']}], **files)
    found, = evaluate(ruleset, THINGS).values()
    assert paths(found, Outcome.INSECURE) == ['svc.things.a', 'svc.things.b'] and found.level is Level.WARNING


def test_two_rules_with_one_id_stay_apart(tmp_path):
    """Question 9 of the document: a message, and neither of the two results is lost."""
    entries = [{'level': 'danger', 'args': ['1']}, {'level': 'warning', 'args': ['2']}, {'level': 'review', 'args': ['7']}]
    ruleset = ruleset_of(tmp_path, {'conditions': ['size', 'equal', '_ARG_0_']}, entries)
    found = evaluate(ruleset, THINGS)
    assert {name: paths(one, Outcome.INSECURE) for name, one in found.items()} == {
        'example': ['svc.things.a'], 'example-2': ['svc.things.b'], 'example-3': []}
    assert [problem.message for problem in ruleset.problems] == [
        f'two rules have this ID; one of them is now example-{number}' for number in (2, 3)]


def test_arguments(tmp_path):
    rule = {'key': 'rule-_ARG_0_', 'conditions': [
        'and', ['size', 'containAtLeastOneOf', '_ARG_1_'], ['on', 'notNull', '_ARG_9_']]}
    ruleset = ruleset_of(tmp_path, rule, [{'level': 'danger', 'args': ['x', ['1', '3']]}])
    found = evaluate(ruleset, THINGS)['rule-x']
    assert paths(found, Outcome.INSECURE) == ['svc.things.a'] and found.text.title == 'About x'
    assert ruleset_of(tmp_path / 'long', {'rationale': '_ARG_0_' * 1000}, [{'args': ['x' * 100_000]}]).problems[0].message == (
        'a text is too long with its arguments')
    assert 'are no list' in ruleset_of(tmp_path / 'wrong', {}, [{'args': 'x'}]).problems[0].message


@pytest.mark.parametrize('entry, level', [({}, 'danger'), ({'level': None}, 'danger'), ({'level': 'low'}, 'danger'),
                                          ({'level': 'review'}, 'review')])
def test_an_entry_without_a_known_level_must_not_look_harmless(tmp_path, entry, level):
    ruleset = ruleset_of(tmp_path, {}, [entry])
    assert ruleset.rules[0].level.value == level and bool(ruleset.problems) is (level == 'danger')


def test_rules_outside_of_rules_are_reported(tmp_path):
    """X-25: a rule that somebody switched on at the wrong place."""
    reader = reader_of(tmp_path, {'findings/example.json': RULE, 'findings/off.json': RULE})
    ruleset = reader.read({'about': 'x', 'rules': {}, 'example.json': [{'enabled': True, 'level': 'warning'}], 'other': 1,
                           'off.json': [{'enabled': False}]}, 'own.json')
    found, = evaluate(ruleset, THINGS).values()
    assert (found.status, found.level, ruleset.about) == (FindingStatus.INCOMPLETE, Level.WARNING, 'x')
    messages = {problem.message for problem in ruleset.problems}
    assert messages >= {"unknown field 'other'", "'example.json' is outside of \"rules\""}


@pytest.mark.parametrize('content', [None, [], {}, {'rules': []}, 'x'])
def test_what_is_no_ruleset(tmp_path, content):
    with pytest.raises(RuleError, match='own.json: has no rules'):
        reader_of(tmp_path, {}).read(content, 'own.json')


def test_entries_of_a_wrong_type(tmp_path):
    ruleset = reader_of(tmp_path, {'findings/example.json': RULE}).read({'rules': {'example.json': 'x'}}, 'own')
    assert 'is no object' in ruleset.problems[0].message
    assert evaluate(ruleset, THINGS)['example'].status is FindingStatus.INCOMPLETE


def test_only_listed_files_are_opened(tmp_path):
    rules = tmp_path / 'rules'
    reader_of(rules, {'a.json': {'x': 1}, 'b/c.json': {'x': 2}, 'large.json': [1] * 1000, 'text.txt': 'x'}, {})
    (rules / 'bytes.json').write_bytes(b'\xff\xfe')
    (rules / 'mark.json').write_bytes(b'\xef\xbb\xbf{}')
    (tmp_path / 'outside.json').write_text('{}', encoding='utf-8')
    folder = RuleFolder([rules], RuleLimits(size=500))
    assert set(folder.names()) == {'a.json', 'b/c.json', 'large.json', 'bytes.json', 'mark.json'}
    assert folder.read('b/c.json') == {'x': 2} and folder.read('mark.json') == {}
    for name, message in (('../outside.json', 'no such file'),
                          (str(tmp_path / 'outside.json'), 'no such file'),
                          ('b/../a.json', 'no such'),
                          ('large.json', 'larger than 500 bytes'), ('bytes.json', 'is not UTF-8')):
        with pytest.raises(RuleError, match=message):
            folder.read(name)
    with pytest.raises(RuleError, match='more than 2 files'):
        RuleFolder([rules], RuleLimits(files=2))
    (rules / 'a.json').unlink()
    with pytest.raises(RuleError, match='cannot be read'):
        folder.read('a.json')


def test_the_first_folder_counts(tmp_path):
    reader_of(tmp_path / 'user', {'a.json': 1})
    reader_of(tmp_path / 'product', {'a.json': 2, 'b.json': 3})
    folder = RuleFolder([tmp_path / 'user', tmp_path / 'product'])
    assert (folder.read('a.json'), folder.read('b.json'), 'c.json' in folder) == (1, 3, False)


def test_a_link_to_another_folder_is_not_followed(tmp_path, monkeypatch):
    """Not every computer lets a test create links, so this one only says where the name leads."""
    reader_of(tmp_path / 'rules', {'link.json': {}, 'plain.json': {}})
    resolve = Path.resolve
    monkeypatch.setattr(Path, 'resolve', lambda path: tmp_path / 'outside.json' if path.name == 'link.json' else resolve(path))
    assert RuleFolder([tmp_path / 'rules']).names() == ('plain.json',)
