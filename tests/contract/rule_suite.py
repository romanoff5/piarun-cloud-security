"""Reusable checks of piarun.rules.Rule. A test hands in one inventory for each outcome that has to be possible."""
import collections

from piarun.model import Level, Place, Resource
from tests.contract.model_samples import place
from tests.contract.suite import problems_of


# expected: {outcome: inventory in which the rule has to decide this about every subject}. Unknown is required.
RuleCase = collections.namedtuple('RuleCase', 'rule expected')


def subjects(rule, inventory):
    return inventory.of_kind(rule.service, rule.kinds) if rule.kinds else (place(rule.service),)


def decisions(rule, inventory):
    """(subject, items) for everything that the rule decides about."""
    return [(subject, tuple(rule.decide(subject, inventory))) for subject in subjects(rule, inventory)]


def _described(rule):
    named = rule.id and rule.service and rule.text.title
    return bool(named) and isinstance(rule.level, Level) and isinstance(rule.kinds, tuple)


def _as_expected(rule, expected):
    for outcome, inventory in expected.items():
        decided = decisions(rule, inventory)
        if not decided or any({item.outcome for item in items} != {outcome} for _, items in decided):
            return False
    return True


def _belongs(item, subject):
    if isinstance(subject, Resource):
        return item.resource == subject.ref
    return isinstance(item.resource, Place) and item.resource.service == subject.service


def _all_items(rule, expected):
    return [(subject, item) for inventory in expected.values()
            for subject, items in decisions(rule, inventory) for item in items]


def rule_problems(case):
    rule, expected = case
    return problems_of({
        'describes itself': lambda: _described(rule),
        'has a case for unknown': lambda: 'unknown' in {outcome.value for outcome in expected},
        'decides as expected': lambda: _as_expected(rule, expected),
        'every item has evidence': lambda: all(item.evidence for _, item in _all_items(rule, expected)),
        'every item belongs to its subject': lambda: all(
            _belongs(item, subject) for subject, item in _all_items(rule, expected)),
        'decides the same again': lambda: _all_items(rule, expected) == _all_items(rule, expected),
    })
