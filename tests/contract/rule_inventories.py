"""Finds, for the conditions of any rule file, collected data that breaks the rule and data that keeps it.

It chooses a value for each question and puts all of them into one small service. Whether the rule then really decides so is
checked by the test. Questions about another object, or with several files, are left out: solve() then finds nothing.
"""
import copy
import itertools
import re

from piarun.model import freeze
from piarun.rules.answers import Truth
from piarun.rules.conditions import Question
from piarun.rules.decisions import INTO_OBJECTS
from piarun.rules.operators import ask
from piarun.rules.paths import Text
from tests.contract.model_samples import ACCOUNT

MET, NOT_MET = Truth.MET, Truth.NOT_MET
PLAIN = [{'x': 1}, True, False, 'None', '', 'x', '0', '1', '10', '100000', '2001-01-01', '2999-01-01', '10.0.0.1',
         '8.8.8.8', '192.0.2.0/24',
         '3.5.140.0/22', [], ['x'], ['x', 'y'], {}, [{'CIDR': '0.0.0.0/0'}], '443-65000', 'a@gmail.com', 'xgmailxcom']
TRIES = 400
OPTIONAL = re.compile(r'\([^()]*\)\?')  # A group that a regular expression can do without.


class Conflict(Exception):
    """Two questions need different values at one place."""


def _candidates(expected):
    """Values that could be an answer: the expected texts alone, in lists, as names of entries and in statements."""
    texts = [text for text in (expected if isinstance(expected, tuple) else [expected]) if isinstance(text, str)]
    for text in texts:
        plain = OPTIONAL.sub('', text).replace('.*', 'x').replace('\\', '').replace('[*]', '*').replace('[.]', '.').replace('$', '')
        yield from (text, plain, text + 'x', [text], [plain], [text, 'x'], {text: {}}, {text: 'x'})
        yield {'Effect': 'Allow', 'Principal': '*', 'Action': text}
        yield {'AWS': f'arn:aws:iam::{text}:root'}
        yield plain.replace('[0-9]+-[0-9]+', '20-30').replace('[0-9]+', ACCOUNT.account)
    yield from PLAIN
    yield {'Effect': 'Allow', 'Principal': '*', 'Action': 'x:y'}
    yield {'AWS': 'arn:aws:iam::222222222222:root'}
    if len(texts) > 1 and all(':' in text for text in texts):  # Actions: one that only the first pattern means.
        yield {'Effect': 'Allow', 'Principal': '*', 'Action': texts[0].replace('*', 'x')}


def _place(question, rule):
    """The names of what a question asks about, or nothing if they depend on another value."""
    names = [part.plain for part in question.path.parts]
    if names[0] == 'this':
        names = [*rule.path, *names[1:]]
    elif names[0] != rule.path[0]:
        names = [*rule.path, *names]
    return () if None in names else tuple(names)


def _in_the_way(way, place, value):
    """Whether something is inside of a value that is no object."""
    if place[-1] is None:
        return False
    return any(other[-1] is not None and other != place and (
        other[:len(place)] == place and not isinstance(value, dict)
        or place[:len(other)] == other and not isinstance(inner, dict)) for other, inner in way.items())


def _merged(way, place, value):
    """The way with one more value, or None if something else is at this place."""
    if _in_the_way(way, place, value):
        return None
    if place not in way:
        return {**way, place: value}
    if way[place] == value:
        return way
    if isinstance(way[place], dict) and isinstance(value, dict):
        return {**way, place: {**way[place], **value}}
    return None


def _answers(question, wanted, rule, way):
    """The way with an answer to one question. A place that ends with None is the name of an object."""
    place, expected = _place(question, rule), question.expected
    if not place or isinstance(expected, Text) and expected.pieces != ('_ACCOUNT_ID_',):
        return
    expected = ACCOUNT.account if isinstance(expected, Text) else expected
    if ask(question.operator, freeze(way.get(place)), expected, rule.now).truth is wanted:  # What is there may do already.
        yield way
    by_name = place[-1] == 'id' and not question.path.whole and question.operator not in INTO_OBJECTS
    for value in _candidates(expected):
        if ask(question.operator, freeze(value), expected, rule.now).truth is wanted:
            yield _merged(way, place, value)
            if by_name and isinstance(value, str) and value:
                yield _merged(way, (*place, None), value)


def _all_parts(parts, wanted, rule, way):
    if not parts:
        yield way
        return
    for first in _ways(parts[0], wanted, rule, way):
        yield from _all_parts(parts[1:], wanted, rule, first)


def _ways(condition, wanted, rule, way):
    """Ways to answer a condition as wanted: {place: value}."""
    if isinstance(condition, Question):
        yield from (found for found in _answers(condition, wanted, rule, way) if found is not None)
    elif condition.word == 'not':
        yield from _ways(condition.parts[0], NOT_MET if wanted is MET else MET, rule, way)
    elif (condition.word == 'and') is (wanted is MET):
        yield from _all_parts(condition.parts, wanted, rule, way)
    else:
        for part in condition.parts:
            yield from _ways(part, wanted, rule, way)


def _put(tree, place, value, names):
    """The value at a place. id is an object with the chosen name, whose own name makes it a resource."""
    node = tree
    for depth, part in enumerate(place):
        name = names.get(place[:depth + 1], 'one') if part == 'id' else part
        if depth == len(place) - 1:
            old = node.get(name)
            node[name] = {**value, **old} if isinstance(old, dict) and isinstance(value, dict) else copy.deepcopy(value)
            return
        node = node.setdefault(name, {})
        if not isinstance(node, dict):
            raise Conflict


def _tree(way, rule):
    names = {place[:-1]: value for place, value in way.items() if place[-1] is None}
    tree = {}
    for place, value in sorted(way.items(), key=lambda pair: len(pair[0])):
        if place[-1] is not None:
            _put(tree, place, value, names)
    if not any(place[:len(rule.path)] == rule.path for place in way if place[-1] is not None):
        _put(tree, rule.path, {}, names)
    _name_objects([tree], rule.path)
    return tree


def _name_objects(nodes, path):
    """Objects of a collection get a name, so that they are resources, as in a report."""
    for part in path:
        children = [(name, child) for node in nodes if isinstance(node, dict) for name, child in node.items()
                    if part in ('id', name)]
        for name, child in children if part == 'id' else ():
            if isinstance(child, dict):
                child.setdefault('name', name)
        nodes = [child for _, child in children]


def unclear(rule, holds):
    """The first tree in which nobody can tell: an object without its fields, a value of a wrong type, or one in its way."""
    *way, last = rule.path
    strange = ((rule.path, {'x': 1}), (rule.path, None), (rule.path, 7), ((*way, last, 'x'), 1), (rule.path[:2], 'text'))
    for path, value in strange:
        tree = {}
        _put(tree, path, value, {})
        if holds(tree):
            return tree
    return None


def solve(rule, wanted, holds):
    """The first tree of a service in which holds(tree) says that the rule decides as wanted, or None."""
    for way in itertools.islice(_ways(rule.condition, wanted, rule, {}), TRIES):
        try:
            tree = _tree(way, rule)
        except (Conflict, AttributeError):
            continue
        if holds(tree):
            return tree
    return None
