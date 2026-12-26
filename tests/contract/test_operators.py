"""Every operator of piarun.rules answers as docs/pci/RULE-FORMAT.md says, and what can be derived from that."""
import datetime
import itertools

import pytest

from piarun.model import Marker, freeze
from piarun.rules.answers import Answer, Truth, all_of, any_of, turned
from piarun.rules.operators import KNOWN, ask
from tests.contract.operator_cases import OPERATOR_CASES
from tests.contract.rule_format import OPERATORS


NOW = datetime.datetime(2026, 12, 26, 12, tzinfo=datetime.timezone.utc)
MET, NOT_MET, UNKNOWN = Truth.MET, Truth.NOT_MET, Truth.UNKNOWN
OPPOSITES = {
    'equal': 'notEqual', 'null': 'notNull', 'empty': 'notEmpty', 'true': 'false', 'lessThan': 'moreOrEqual',
    'moreThan': 'lessOrEqual', 'containString': 'notContainString', 'match': 'notMatch',
    'containAtLeastOneOf': 'containNoneOf',
    'withKey': 'withoutKey', 'withKeyCaseInsensitive': 'withoutKeyCaseInsensitive', 'olderThan': 'newerThan',
    'inSubnets': 'notInSubnets', 'isPrivateSubnet': 'isPublicSubnet', 'containAction': 'notContainAction'}
# Operators that answer without a value, except "equal" and "notEqual", which do it for the expected text None only.
ANSWER_ABSENCE = {'null', 'notNull', 'notEqual', 'notEmpty', 'notContainString', 'notMatch', 'containNoneOf'}


def truth(name, value, expected):
    return ask(name, freeze(value), expected, NOW).truth


@pytest.mark.parametrize('case', OPERATOR_CASES, ids=lambda case: f'{case.operator}-{case.value!r}'[:60])
def test_every_case_of_the_document(case):
    assert truth(case.operator, case.value, case.expected).value == case.outcome


def test_no_operator_is_missing_and_none_is_more():
    assert KNOWN == OPERATORS


@pytest.mark.parametrize('case', [case for case in OPERATOR_CASES if case.operator in OPPOSITES and case.value is not None],
                         ids=lambda case: f'{case.operator}-{case.value!r}'[:60])
def test_opposite_operators_have_opposite_answers(case):
    opposite = truth(OPPOSITES[case.operator], case.value, case.expected)
    assert turned(Answer(opposite)).truth.value == case.outcome


@pytest.mark.parametrize('name', sorted(KNOWN))
def test_no_value_is_the_same_however_it_is_said(name):
    expected = next(case.expected for case in OPERATOR_CASES if case.operator == name)
    absent, null = (ask(name, value, expected, NOW) for value in (Marker.ABSENT, None))
    assert absent == null and (absent.truth is UNKNOWN) is (name not in ANSWER_ABSENCE)
    assert absent.why or absent.truth is not UNKNOWN


@pytest.mark.parametrize('name', sorted(KNOWN))
def test_a_secret_is_there_and_nothing_else_is_known(name):
    expected = next(case.expected for case in OPERATOR_CASES if case.operator == name)
    known = {'null': NOT_MET, 'notNull': MET}
    assert ask(name, Marker.PRESENT, expected, NOW).truth is known.get(name, UNKNOWN)


def test_reasons_never_contain_the_value():
    for case in OPERATOR_CASES:
        answer = ask(case.operator, freeze(case.value), case.expected, NOW)
        assert (answer.why != '') is (answer.truth is UNKNOWN)
        assert not isinstance(case.value, str) or len(case.value) < 4 or case.value not in answer.why


def test_an_operator_that_nobody_knows():
    assert ask('resembles', 'a', 'a', NOW) == (UNKNOWN, 'an operator that nobody knows')


def completions(parts):
    """What the parts can be once everything is known."""
    return itertools.product(*((MET, NOT_MET) if part is UNKNOWN else (part,) for part in parts))


@pytest.mark.parametrize('parts', [parts for size in range(5) for parts in itertools.product(Truth, repeat=size)],
                         ids=lambda parts: '+'.join(part.value for part in parts) or 'nothing')
def test_unknown_only_if_it_can_change_the_result(parts):
    for group, known in ((all_of, all), (any_of, any)):
        possible = {known(part is MET for part in whole) for whole in completions(parts)}
        expected = UNKNOWN if len(possible) == 2 else MET if possible == {True} else NOT_MET
        assert group(map(Answer, parts)).truth is expected


def test_groups_turned_and_nested():
    """not (a and b) is (not a or not b), also for unknown parts, and in every depth."""
    for one, two, three in itertools.product(map(Answer, Truth), repeat=3):
        assert turned(all_of([one, two])) == any_of([turned(one), turned(two)])
        assert turned(any_of([one, all_of([two, three])])) == all_of([turned(one), any_of([turned(two), turned(three)])])
    assert all_of([Answer(MET), Answer(UNKNOWN, 'first'), Answer(UNKNOWN, 'second')]).why == 'first'


def test_parts_after_the_decision_are_not_asked():
    def parts(first):
        yield Answer(first)
        raise AssertionError('asked')

    assert all_of(parts(NOT_MET)).truth is NOT_MET and any_of(parts(MET)).truth is MET
