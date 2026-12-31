"""Operators for the principals in statements of AWS policies.

https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_principal.html
"""
from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any

from piarun.rules.answers import Undecided, any_element
from piarun.rules.reading import elements_of, plain_text, texts_of


EVERYONE = '*'
ACCOUNT = re.compile(r'[0-9]{12}')
OWNED = re.compile(r'arn:[^:]*:[^:]*:[^:]*:([0-9]{12}):(.+)', re.DOTALL)


def _principals(value: Any) -> list[Any]:
    """Principals of AWS in a statement, or in what its Principal is: a text, a list, or an object with AWS."""
    if isinstance(value, Mapping) and 'Principal' in value:
        value = value['Principal']
    if isinstance(value, Mapping):
        value = value.get('AWS')
    if not isinstance(value, (str, tuple, list)):
        raise Undecided('no principal of AWS')
    return elements_of(value)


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
