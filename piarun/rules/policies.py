"""Operators for statements of AWS policies and their principals.

https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements.html
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import re
from typing import Any

from piarun.rules.answers import Undecided, any_element
from piarun.rules.reading import is_missing, plain_text, texts_of


EVERYONE = '*'
ACCOUNT = re.compile(r'[0-9]{12}')
OWNED = re.compile(r'arn:[^:]*:[^:]*:[^:]*:([0-9]{12}):(.+)', re.DOTALL)


def covers(pattern: str, name: str) -> bool:
    """Whether a pattern of IAM means the whole name: * is any text, ? is one character. The name can be a pattern, too.

    It needs no more steps than both lengths multiplied, however the pattern looks.
    """
    at, star, again = 0, -1, 0
    place = 0
    while place < len(name):
        if at < len(pattern) and pattern[at] == '*':
            star, again, at = at, place, at + 1
        elif at < len(pattern) and (pattern[at] == name[place] or pattern[at] == '?' and name[place] != '*'):
            at, place = at + 1, place + 1
        elif star >= 0:
            again += 1
            at, place = star + 1, again
        else:
            return False
    return not pattern[at:].strip('*')


def overlap(one: str, two: str) -> bool:
    """Whether there is a name that both patterns mean. s3:Get* and s3:*Object have some in common."""
    if not any(sign in text for text in (one, two) for sign in '*?'):
        return one == two
    if '*' not in two and '?' not in two:
        return covers(one, two)
    reached = {0}  # Places in the second pattern that can be reached with the part of the first one so far.
    for sign in (*one, ''):
        reached = _skipped(reached, two)
        if not sign:
            break
        if sign == '*':
            reached = set(range(min(reached), len(two) + 1)) if reached else reached
        else:
            reached = {after for place in reached if place < len(two) for after in _after(two, place, sign)}
    return len(two) in reached


def _skipped(places: set[int], pattern: str) -> set[int]:
    """The places, and those behind each * that follows, because it can mean nothing."""
    found = set(places)
    for place in places:
        while place < len(pattern) and pattern[place] == '*':
            place += 1
            found.add(place)
    return found


def _after(pattern: str, place: int, sign: str) -> tuple[int, ...]:
    """Where the pattern goes on after one character of the other one, which can be ?."""
    if pattern[place] == '*':
        return (place,)
    return (place + 1,) if '?' in (sign, pattern[place]) or sign == pattern[place] else ()


def _statement(value: Any) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise Undecided('not a statement of a policy')
    return value


def _elements(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (tuple, list)) else [value]


def _actions(value: Any) -> tuple[str, list[Any]]:
    """The element that names actions, and its patterns."""
    statement = _statement(value)
    for field in ('Action', 'NotAction'):
        if not is_missing(statement.get(field)):
            return field, _elements(statement[field])
    raise Undecided('a statement without actions')


def _named(patterns: list[Any], action: str, meets: Callable[[str, str], bool]) -> bool:
    return any_element(patterns, lambda pattern: meets(plain_text(pattern, 'an action that is no text').lower(), action))


def contain_one_action(value: Any, expected: Any) -> bool:
    """Whether the statement covers one of the actions. NotAction covers everything that it does not name.

    An expected action with a wildcard means many. Then one of them is enough.
    """
    field, patterns = _actions(value)
    meets = overlap if field == 'Action' else covers
    return any_element([name.lower() for name in texts_of(expected)],
                       lambda action: _named(patterns, action, meets) is (field == 'Action'))


def contain_every_action(value: Any, expected: Any) -> bool:
    """Whether the statement covers all actions that the expected one means, such as s3:*.

    One pattern of Action has to do it alone. NotAction does it if it names none of them.
    """
    field, patterns = _actions(value)
    action = plain_text(expected, 'an expected action that is no text').lower()
    return _named(patterns, action, covers if field == 'Action' else overlap) is (field == 'Action')


def contain_action(value: Any, expected: Any) -> bool:
    return contain_one_action(value, expected)


def not_contain_action(value: Any, expected: Any) -> bool:
    return not contain_one_action(value, expected)


def _principals(value: Any) -> list[Any]:
    """Principals of AWS in a statement, or in what its Principal is: a text, a list, or an object with AWS."""
    if isinstance(value, Mapping) and 'Principal' in value:
        value = value['Principal']
    if isinstance(value, Mapping):
        value = value.get('AWS')
    if not isinstance(value, (str, tuple, list)):
        raise Undecided('no principal of AWS')
    return _elements(value)


def _owner(principal: Any) -> str:
    """The account of a principal. Everyone belongs to none."""
    text = plain_text(principal, 'a principal that is no text')
    owned = OWNED.fullmatch(text)
    if owned or ACCOUNT.fullmatch(text):
        return owned[1] if owned else text
    if text == EVERYONE:
        return ''
    raise Undecided('a principal without an account')


def _accounts(expected: Any) -> list[str]:
    known = texts_of(expected)
    if not known or not all(map(ACCOUNT.fullmatch, known)):
        raise Undecided('no number of an account to compare with')
    return known


def is_cross_account(value: Any, expected: Any) -> bool:
    known = _accounts(expected)
    return any_element(_principals(value), lambda principal: _owner(principal) not in known)


def is_same_account(value: Any, expected: Any) -> bool:
    known = _accounts(expected)
    return any_element(_principals(value), lambda principal: _owner(principal) in known)


def is_account_root(value: Any, expected: Any) -> bool:
    """The account as a whole, by its number or as root."""
    known = _accounts(expected)

    def whole(principal: Any) -> bool:
        owned = OWNED.fullmatch(plain_text(principal, 'a principal that is no text'))
        return _owner(principal) in known and (owned is None or owned[2] == 'root')

    return any_element(_principals(value), whole)
