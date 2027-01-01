"""Operators for the actions that a statement of an AWS policy names.

An action has no case. In a rule file, a pattern such as s3:Get* means many actions, and one of them is enough. If two patterns
overlap only in part, the actions that AWS has decide whether they have one in common.
https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_action.html
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import functools
import json
from pathlib import Path
from typing import Any

from piarun.rules.answers import Undecided, any_element
from piarun.rules.patterns import covers, overlap
from piarun.rules.reading import elements_of, is_missing, plain_text, texts_of


TABLE = Path(__file__).with_name('data') / 'aws-actions.json'  # docs/pci/PCI-06/ACTION-TABLE.md


@functools.cache
def _table() -> Mapping[str, frozenset[str]]:
    """The actions of each service in the table, in small letters and with the name of the service."""
    services = json.loads(TABLE.read_text(encoding='utf-8'))['services']
    return {name: frozenset(f'{name}:{action.lower()}' for action in service['actions']) for name, service in services.items()}


@functools.lru_cache(maxsize=4096)
def _fitting(pattern: str, service: str) -> frozenset[str]:
    """The actions of a service that AWS has and that a pattern means. Remembered, because policies repeat their patterns."""
    known = _table().get(service, frozenset())
    if '*' not in pattern and '?' not in pattern:
        return known & {pattern}
    return frozenset(name for name in known if covers(pattern, name))


def _known(expected: str) -> tuple[str, frozenset[str]]:
    """The service that the pattern of a rule names, and the actions that it means. None if the service is not in the table."""
    service = expected.partition(':')[0]
    return service, _fitting(expected, service)


def _allows(pattern: str, expected: str) -> bool:
    """Whether a pattern of a statement means one of the expected actions.

    A pattern for no action that AWS has allows what AWS may add. It counts if all of that would be expected.
    """
    if covers(pattern, expected) or covers(expected, pattern):
        return True
    if not overlap(pattern, expected):
        return False
    service, known = _known(expected)
    return not known or not known.isdisjoint(_fitting(pattern, service))


def _allows_every(pattern: str, expected: str) -> bool:
    if covers(pattern, expected):
        return True
    service, known = _known(expected)
    return bool(known) and known <= _fitting(pattern, service)


def _allows_besides(pattern: str, expected: str, others: list[str]) -> bool:
    """Whether a pattern of a statement means an expected action that is none of the others, also one that AWS does not have."""
    if any(covers(other, pattern) for other in others) or not overlap(pattern, expected):
        return False
    service, known = _known(expected)
    known &= _fitting(pattern, service)
    return not known or bool(known.difference(*(_fitting(other, service) for other in others)))


def _statement(value: Any) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise Undecided('not a statement of a policy')
    return value


def _actions(value: Any) -> tuple[str, list[Any]]:
    """The element that names actions, and its patterns."""
    statement = _statement(value)
    for field in ('Action', 'NotAction'):
        if not is_missing(statement.get(field)):
            return field, elements_of(statement[field])
    raise Undecided('a statement without actions')


def _named(patterns: list[Any], action: str, meets: Callable[[str, str], bool]) -> bool:
    return any_element(patterns, lambda pattern: meets(plain_text(pattern, 'an action that is no text').lower(), action))


def contain_one_action(value: Any, expected: Any) -> bool:
    """Whether the statement covers one of the actions. NotAction covers everything that it does not name.

    An expected action with a wildcard means many. Then one of them is enough.
    """
    field, patterns = _actions(value)
    meets = _allows if field == 'Action' else covers
    return any_element([name.lower() for name in texts_of(expected)],
                       lambda action: _named(patterns, action, meets) is (field == 'Action'))


def contain_every_action(value: Any, expected: Any) -> bool:
    """Whether the statement covers all actions that the expected one means, such as s3:*.

    One pattern of Action has to do it alone. NotAction does it if it names none of them.
    """
    field, patterns = _actions(value)
    action = plain_text(expected, 'an expected action that is no text').lower()
    return _named(patterns, action, _allows_every if field == 'Action' else overlap) is (field == 'Action')


def contain_action_besides(value: Any, expected: Any) -> bool:
    """Whether the statement covers an action that the first pattern means and none of the others.

    NotAction leaves such actions open, at least those that AWS adds later, unless one of its patterns names them all.
    """
    field, patterns = _actions(value)
    action, *others = [plain_text(name, 'an expected action that is no text').lower() for name in elements_of(expected)] or ['']
    if not action:
        raise Undecided('no expected action')
    if field == 'NotAction':
        return not _named(patterns, action, _allows_every)
    return _named(patterns, action, lambda pattern, wanted: _allows_besides(pattern, wanted, others))


def contain_action(value: Any, expected: Any) -> bool:
    return contain_one_action(value, expected)


def not_contain_action(value: Any, expected: Any) -> bool:
    return not contain_one_action(value, expected)
