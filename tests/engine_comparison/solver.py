"""Finds collected data in which chosen conditions of a rule are met.

Conditions that ask for the same place are answered together with one value, so that rules with many conditions take no longer.
Values, names and trees come from tests/contract/rule_inventories.py.
"""
import collections
import copy
import functools
import itertools
import json

from piarun.model import freeze
from piarun.rules.conditions import Question
from piarun.rules.decisions import INTO_OBJECTS
from piarun.rules.operators import ask
from piarun.rules.paths import ACCOUNT as ACCOUNT_ID, Text
from tests.contract.rule_inventories import ACCOUNT, MET, NOT_MET, Conflict, _candidates, _place, _tree


BRANCHES, ATTEMPTS = 8, 6
ABSENT = object()
OTHER_ACCOUNT = 'arn:aws:iam::222222222222:root'
NAME_WANTED = {(operator + case, wanted) for case in ('', 'CaseInsensitive')
               for operator, wanted in (('withKey', MET), ('withoutKey', NOT_MET))}
ABOUT_NAMES = {operator for operator, _ in NAME_WANTED}  # No provider gives a text where a rule asks for a name inside.


def _turned(wanted):
    return NOT_MET if wanted is MET else MET


def _all(parts, wanted):
    """Every way to answer all parts as wanted."""
    if not parts:
        yield ()
        return
    for first in ways(parts[0], wanted):
        for rest in _all(parts[1:], wanted):
            yield (*first, *rest)


def ways(condition, wanted):
    """Lists of (question, wanted answer) that together answer a condition as wanted."""
    if isinstance(condition, Question):
        yield ((condition, wanted),)
    elif condition.word == 'not':
        yield from ways(condition.parts[0], _turned(wanted))
    elif (condition.word == 'and') is (wanted is MET):
        yield from _all(condition.parts, wanted)
    else:
        for part in condition.parts:
            yield from ways(part, wanted)


def _expected(question):
    """The expected value, or None if it depends on another value."""
    expected = question.expected
    if isinstance(expected, Text):
        return expected.plain and expected.plain.replace(ACCOUNT_ID, ACCOUNT.account)
    return expected


def _asks_for_a_name(question):
    return question.path.parts[-1].plain == 'id' and not question.path.whole and question.operator not in INTO_OBJECTS


def _by_place(answers, rule):
    """{place: [(question, wanted)]}, or None if a place or an expected value depends on another value."""
    found = collections.defaultdict(list)
    for question, wanted in answers:
        place = _place(question, rule)
        if not place or _expected(question) is None:
            return None
        found[(*place, None) if place[-1] == 'id' and _asks_for_a_name(question) else place].append((question, wanted))
    return found


@functools.cache
def _answer(operator, value, expected, now):
    return ask(operator, None if value is ABSENT else freeze(json.loads(value)), expected, now).truth


@functools.cache
def _suggested(expected, names):
    """{text: value} that could answer questions with these expected values. Objects have all of these names."""
    wanted, foreign = dict.fromkeys(names, {}), [OTHER_ACCOUNT] if ACCOUNT.account in expected else []
    every = itertools.chain(foreign, *map(_candidates, expected))
    values = [wanted, *({**wanted, **value} if isinstance(value, dict) else value for value in every)] if names else every
    return {ABSENT: ABSENT, **{json.dumps(value): value for value in values}}


def _wanted_names(asked):
    return tuple(dict.fromkeys(
        _expected(question) for question, wanted in asked if (question.operator, wanted) in NAME_WANTED))


def _values(place, asked, inside, now):
    """A few values that answer all questions about a place. inside: something is asked about a part of this value."""
    tests = {(question.operator, _expected(question), wanted) for question, wanted in asked}
    values = _suggested(tuple(dict.fromkeys(_expected(question) for question, _ in asked)), _wanted_names(asked)).items()
    if place[-1] is None:
        values = ((text, value) for text, value in values if isinstance(value, str) and value)
    elif inside or any(operator in ABOUT_NAMES for operator, _, _ in tests):
        values = ((text, value) for text, value in values if isinstance(value, dict))
    fitting = (value for text, value in values
               if all(_answer(operator, text, expected, now) is wanted for operator, expected, wanted in tests))
    return list(itertools.islice(fitting, ATTEMPTS))


def _combinations(places, now):
    """{place: value}, a few of them. The first one leaves out every value whose absence is an answer."""
    choices = {place: _values(place, asked, any(other[:len(place)] == place and other[-1] is not None and other != place
                                                for other in places), now) for place, asked in places.items()}
    if not all(choices.values()):
        return
    for number in range(min(ATTEMPTS, max(map(len, choices.values()), default=1))):
        chosen = {place: values[min(number, len(values) - 1)] for place, values in choices.items()}
        yield copy.deepcopy({place: value for place, value in chosen.items() if value is not ABSENT})


def solve(rule, wanted, holds):
    """The first service in which holds(service) confirms that the conditions of the rule are answered as wanted, or None."""
    for answers in itertools.islice(ways(rule.condition, wanted), BRANCHES):
        places = _by_place(answers, rule)
        for way in _combinations(places, rule.now) if places is not None else ():
            try:
                tree = _tree(way, rule)
            except (Conflict, AttributeError):
                continue
            if holds(tree):
                return tree
    return None
