"""How operators read observed and expected values: as text, as a number, as elements."""
from __future__ import annotations

from collections.abc import Mapping
import datetime
import decimal
import re
from typing import Any

from piarun.model import Marker
from piarun.rules.answers import Undecided


NUMBER = re.compile(r'[+-]?[0-9]+(\.[0-9]+)?')


def is_missing(value: Any) -> bool:
    return value is None or value is Marker.ABSENT


def _notation(value: Any) -> str:
    """A value inside of a list or object, in the notation of Python."""
    if isinstance(value, (Mapping, tuple, list)):
        return text_of(value)
    if value is Marker.ABSENT:
        return 'None'
    return repr(str(value)) if isinstance(value, (str, datetime.datetime)) else repr(value)


def text_of(value: Any) -> str:
    """The text that rule files compare with."""
    if value is Marker.PRESENT:
        raise Undecided('the value is a secret')
    if isinstance(value, Mapping):
        return '{' + ', '.join(f'{name!r}: {_notation(item)}' for name, item in value.items()) + '}'
    if isinstance(value, (tuple, list)):
        return '[' + ', '.join(map(_notation, value)) + ']'
    return 'None' if value is Marker.ABSENT else str(value)


def texts_of(value: Any) -> list[str]:
    """Texts of the elements. A single value is a list with one element."""
    return [text_of(element) for element in value] if isinstance(value, (tuple, list)) else [text_of(value)]


def number_of(value: Any) -> decimal.Decimal:
    if isinstance(value, float) or (isinstance(value, int) and not isinstance(value, bool)):
        return decimal.Decimal(repr(value) if isinstance(value, float) else value)
    if isinstance(value, str) and NUMBER.fullmatch(value.strip()):
        return decimal.Decimal(value.strip())
    raise Undecided('not a number')


def plain_text(value: Any, problem: str) -> str:
    """The value, if it is a text already."""
    if not isinstance(value, str):
        raise Undecided(problem)
    return value


def elements_of(value: Any) -> list[Any]:
    """The elements of a list. A single value is a list with one element."""
    return list(value) if isinstance(value, (tuple, list)) else [value]
