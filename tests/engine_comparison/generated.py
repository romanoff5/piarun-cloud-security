"""Collected data for one rule, made from its conditions: every condition decides alone, once met and once not met.

A case is a small service. Its name says what it is: "condition-2-met", "condition-2-met-without-its-value". The name can stand
for a Region, and the scanner accepts only letters, digits and hyphens there.
"""
import copy
import dataclasses

from piarun.model import Outcome
from piarun.rules.conditions import Group, Question
from tests.contract.declared import inventory_of
from tests.contract.rule_inventories import MET, NOT_MET, _place
from tests.contract.rule_suite import decisions, outcome_of
from tests.engine_comparison.solver import solve


ONE = 'one'  # The name that solve() gives to an object.
MANY = 40  # Questions of a rule. Only an included file with policy conditions makes more.
HALVES = ('0.0.0.0/1', '128.0.0.0/1')
STRANGE = {'number': 7, 'text': 'text', 'object': {'x': 1}, 'list': ['x']}


def _not(condition):
    return Group('not', (condition,))


def questions(condition, others=()):
    """(question, conditions that have to be met so that this question alone decides) for each question of a rule."""
    if isinstance(condition, Question):
        yield condition, others
        return
    for position, part in enumerate(condition.parts):
        beside = (*condition.parts[:position], *condition.parts[position + 1:])
        yield from questions(part, (*others, *(map(_not, beside) if condition.word == 'or' else beside)))


def _all_say(rule, outcome):
    def holds(tree):
        said = [outcome_of(item) for _, items in decisions(rule, inventory_of(tree)) for item in items]
        return bool(said) and set(said) == {outcome}
    return holds


def _data_for(rule, *conditions):
    """A service in which all of these conditions are met for the objects of the rule, or None."""
    whole = dataclasses.replace(rule, condition=Group('and', conditions), doubt='')
    return solve(whole, MET, _all_say(whole, Outcome.INSECURE))


def _name_in(node, part):
    """The name behind a part of a path. solve() gives an object one name, and sometimes a rule decides which."""
    if part != 'id' or not isinstance(node, dict) or not node:
        return part
    return ONE if ONE in node else next(iter(node))


def _parent(tree, place):
    """The object that holds a value, or None if it is not in this tree."""
    for part in place[:-1]:
        tree = tree.get(_name_in(tree, part)) if isinstance(tree, dict) else None
    return tree if isinstance(tree, dict) and _name_in(tree, place[-1]) in tree else None


def _changed(tree, place, change):
    """A copy of the tree after change(object that holds the value, name of the value)."""
    tree = copy.deepcopy(tree)
    parent = _parent(tree, place)
    change(parent, _name_in(parent, place[-1]))
    return tree


def _with_a_value(question):
    return dataclasses.replace(question, operator='notNull', expected='')


def _decisive(rule, question, others):
    """{met or not met: data}. If a missing value was the answer, there is a second case with a value."""
    for name, wanted in (('met', question), ('not-met', _not(question))):
        tree = _data_for(rule, wanted, *others) or _data_for(rule, wanted)
        if tree is None:
            continue
        yield name, tree
        place = _place(question, rule)
        if place and _parent(tree, place) is None and question.operator not in ('null', 'notNull'):
            value = _data_for(rule, _with_a_value(question), wanted, *others)
            if value is not None:
                yield f'{name}-by-a-value', value


def _damaged(rule, question, name, tree, wrong_types):
    place = _place(question, rule)
    if not place or len(place) < 2 or _parent(tree, place) is None:
        return
    yield f'{name}-without-its-value', _changed(tree, place, lambda parent, last: parent.pop(last))
    for kind, value in {'null': None, **(STRANGE if wrong_types else {})}.items():
        yield f'{name}-{kind}-instead', _changed(tree, place, lambda parent, last, value=value: parent.update({last: value}))


def _chosen(rule, tried):
    """(number, question, others). Rules that include the same long file share its questions: the first rule asks them."""
    asked = list(enumerate(questions(rule.condition), 1))
    for number, (question, others) in asked:
        name = question.operator, question.expected, question.path.parts[-2:]
        if len(asked) <= MANY or name not in tried:
            yield number, question, others
        tried.add(name)


def _halves(rule, question, tree):
    """Two ranges that together are the whole internet, and one of them alone, where a rule asks for that."""
    place = _place(question, rule)
    if question.operator == 'openToEveryoneWith' and tree is not None and _parent(tree, place) is not None:
        for name, ranges in {'both-halves': HALVES, 'one-half': HALVES[:1]}.items():
            listed = [{rule.path[-1]: text} for text in ranges]
            yield name, _changed(tree, place, lambda parent, last, listed=listed: parent.update({last: listed}))


def cases_of(rule, tried, wrong_types=False):
    """{name: services}. tried: a set, shared by all rules. wrong_types: also values that no collector gives."""
    found = {'everything-wrong': solve(rule, MET, _all_say(rule, Outcome.INSECURE)),
             'careful': solve(rule, NOT_MET, _all_say(rule, Outcome.SECURE))}
    for number, question, others in _chosen(rule, tried):
        found.update(_halves(rule, question, found['everything-wrong']))
        for name, tree in _decisive(rule, question, others):
            name = f'condition-{number}-{name}'
            found[name] = tree
            found.update(_damaged(rule, question, name, tree, wrong_types))
    for name in ('everything-wrong', 'careful'):
        found[f'{name}-in-a-list'] = found[name] and _in_a_list(rule, found[name])
    return {name: tree for name, tree in found.items() if tree is not None}


def _in_a_list(rule, tree):
    """The same data with the last objects of the path in a list, or None. Many providers answer so."""
    *way, last = rule.path[:len(rule.path) - rule.path[::-1].index('id')] if 'id' in rule.path else ('',)
    if last != 'id' or way.count('id') == 0:
        return None
    parent = _parent(tree, tuple(way))
    if parent is None or not isinstance(parent[_name_in(parent, way[-1])], dict):
        return None
    return _changed(tree, tuple(way), lambda holder, name: holder.update({name: list(holder[name].values())}))


def _shared(rule, tree):
    """The first object of the rule's path, or None if the tree has something beside it."""
    if 'id' not in rule.path:
        return None
    for name in (*rule.path[:rule.path.index('id')], ONE):
        if not isinstance(tree, dict) or list(tree) != [name]:
            return None
        tree = tree[name]
    return tree


def _joined(rule, objects):
    for part in reversed(rule.path[:rule.path.index('id')]):
        objects = {part: objects}
    return objects


def together(rule, cases):
    """The cases as few services: each one that can is an object of the same service, under the name of the case.

    Null and values of a wrong type are apart, because an error there makes today's engine forget everything about the rule.
    """
    joined, alone = {'together': {}, 'together-with-null': {}}, {}
    for name, tree in cases.items():
        one = _shared(rule, tree)
        if one is None:
            alone[name] = tree
        else:
            joined['together-with-null' if name.endswith('-instead') else 'together'][name] = one
    return {**alone, **{name: _joined(rule, objects) for name, objects in joined.items() if objects}}
