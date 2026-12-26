"""Operators for texts, for elements of lists and for names in objects."""
from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any

from piarun.rules.answers import Undecided
from piarun.rules.reading import is_missing, text_of, texts_of


def contain_string(value: Any, expected: Any) -> bool:
    return text_of(expected) in text_of(value)


def not_contain_string(value: Any, expected: Any) -> bool:
    return not contain_string(value, expected)


def _begins(text: str, expected: Any) -> bool:
    try:
        return any(re.match(pattern, text) for pattern in texts_of(expected))
    except re.error:
        raise Undecided('not a regular expression') from None


def matches(value: Any, expected: Any) -> bool:
    """The text begins with a match for one of the expressions."""
    return _begins(text_of(value), expected)


def not_matches(value: Any, expected: Any) -> bool:
    return not matches(value, expected)


def match_in_list(value: Any, expected: Any) -> bool:
    if not isinstance(value, (str, tuple, list)):
        raise Undecided('neither a list nor a text')
    _begins('', expected)  # An expression that is wrong is wrong for an empty list, too.
    return any(_begins(text, expected) for text in texts_of(value))


def contain_one_of(value: Any, expected: Any) -> bool:
    return not set(texts_of(expected)).isdisjoint(texts_of(value))


def contain_none_of(value: Any, expected: Any) -> bool:
    return not contain_one_of(value, expected)


def contain_other_than(value: Any, expected: Any) -> bool:
    """An element that is not among the expected ones. Empty elements do not count."""
    elements = value if isinstance(value, (tuple, list)) else [value]
    known = set(texts_of(expected))
    return any(text_of(element) not in known for element in elements
               if not is_missing(element) and element != '' and element != () and element != {})


def _names(value: Any) -> list[str]:
    """Names in an object or elements of a list. A text has none."""
    if isinstance(value, Mapping):
        return list(value)
    if isinstance(value, (tuple, list)):
        return texts_of(value)
    if isinstance(value, str):
        return []
    raise Undecided('neither an object nor a list')


def with_key(value: Any, expected: Any) -> bool:
    return text_of(expected) in _names(value)


def without_key(value: Any, expected: Any) -> bool:
    return not with_key(value, expected)


def with_key_in_any_case(value: Any, expected: Any) -> bool:
    return text_of(expected).casefold() in (name.casefold() for name in _names(value))


def without_key_in_any_case(value: Any, expected: Any) -> bool:
    return not with_key_in_any_case(value, expected)
