"""Operators that look at a value as a whole: its text, whether there is one, whether it is empty, its size."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from piarun.model import Marker
from piarun.rules.answers import Undecided
from piarun.rules.reading import is_missing, number_of, text_of


NONE = 'None'
BOOLEANS = {'true': True, 'false': False}


def equal(value: Any, expected: Any) -> bool:
    """The expected text None asks for absence."""
    if text_of(expected) == NONE:
        return is_null(value, None)
    if is_missing(value):
        raise Undecided('no value')
    return text_of(value) == text_of(expected)


def not_equal(value: Any, expected: Any) -> bool:
    """Without a value it is met, so that the item does not look clean."""
    if is_missing(value):
        return text_of(expected) != NONE
    return not equal(value, expected)


def _boolean(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in BOOLEANS:
        return BOOLEANS[value.lower()]
    raise Undecided('neither true nor false')


def is_true(value: Any, _: Any) -> bool:
    return _boolean(value)


def is_false(value: Any, _: Any) -> bool:
    return not _boolean(value)


def is_null(value: Any, _: Any) -> bool:
    return is_missing(value) or value == NONE


def is_not_null(value: Any, _: Any) -> bool:
    return not is_null(value, None)


def is_empty(value: Any, _: Any) -> bool:
    """Without entries, or with nothing but null in a list."""
    if value is Marker.PRESENT:
        raise Undecided('the value is a secret')
    if isinstance(value, Mapping):
        return not value
    return isinstance(value, (tuple, list)) and all(is_missing(element) for element in value)


def is_not_empty(value: Any, _: Any) -> bool:
    return not is_empty(value, None)


def less_than(value: Any, expected: Any) -> bool:
    return number_of(value) < number_of(expected)


def less_or_equal(value: Any, expected: Any) -> bool:
    return number_of(value) <= number_of(expected)


def more_than(value: Any, expected: Any) -> bool:
    return number_of(value) > number_of(expected)


def more_or_equal(value: Any, expected: Any) -> bool:
    return number_of(value) >= number_of(expected)


def _length(value: Any) -> int:
    if not isinstance(value, (str, tuple, list, Mapping)):
        raise Undecided('nothing that has a length')
    return len(value)


def length_less_than(value: Any, expected: Any) -> bool:
    return _length(value) < number_of(expected)


def length_more_than(value: Any, expected: Any) -> bool:
    return _length(value) > number_of(expected)


def length_equal(value: Any, expected: Any) -> bool:
    return _length(value) == number_of(expected)
