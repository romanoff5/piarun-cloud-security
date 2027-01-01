"""Collected values as JSON has them: names are text, and a value is text, a number, true, false, null, a list or an object.

What cannot be written is an error that names the place and the type, never the value. Nothing is left out without a word.
"""
from __future__ import annotations

import base64
from collections import deque
from collections.abc import Mapping, Set
import datetime
import decimal
import enum
import ipaddress
import math
import operator
from typing import Any
import uuid

from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import COMPACT, Limits, dump


SCALARS = frozenset({str, int, bool, type(None)})  # Nearly every value. They are looked at first, because reports are large.
# Values with one usual text. A time is written as Python shows it: 2026-01-02 03:04:05+00:00
AS_TEXT = (datetime.date, datetime.time, datetime.timedelta, decimal.Decimal, uuid.UUID, ipaddress.IPv4Address,
           ipaddress.IPv6Address, ipaddress.IPv4Network, ipaddress.IPv6Network)
NEVER_WRITTEN = 'credentials'  # An object of an SDK can hold what it signed in with.


def plain(value: Any, unreadable: list[str] | None = None, limits: Limits = Limits()) -> Any:
    """The value for JSON, with sorted names. The value itself is not changed.

    unreadable: gets the place of each object that shows no fields. Such an object becomes {}, so the reader of the result has
    to be told. Without this list it is an error.
    """
    return _Conversion(unreadable, limits).convert(value, ())


def comparable_text(value: Any) -> str:
    """The same text for the same value in a scan or in saved results."""
    return dump(plain(value, []), COMPACT)


_first = operator.itemgetter(0)


def _text(place: tuple[str, ...]) -> str:
    return '.'.join(place) or 'results'


def _name(name: Any, place: tuple[str, ...]) -> str:
    if isinstance(name, str):
        return str.__str__(name.value if isinstance(name, enum.Enum) else name)
    if name is None or isinstance(name, (int, float)):  # true and false are numbers here.
        return dump(name)
    raise SchemaError(_text(place), f'a name of the type {type(name).__name__}')


def _fields(value: Any) -> dict[str, Any] | None:
    """What an object of an SDK shows. None if it is no such object."""
    if isinstance(value, type) or not hasattr(value, '__dict__'):
        return None
    return {name: item for name, item in vars(value).items() if not name.startswith('_') and name != NEVER_WRITTEN}


class _Conversion:
    def __init__(self, unreadable: list[str] | None, limits: Limits) -> None:
        self.unreadable, self.limits = unreadable, limits
        self.around: set[int] = set()  # The containers that the present value is inside of.

    def convert(self, value: Any, place: tuple[str, ...]) -> Any:
        if type(value) in SCALARS:
            return value
        if type(value) in (dict, list):
            return self._container(value, place)
        if isinstance(value, enum.Enum):
            return self.convert(value.value, place)
        if isinstance(value, float):
            if not math.isfinite(value):
                raise SchemaError(_text(place), 'a number that JSON does not have')
            return float(value)
        if isinstance(value, (str, int)):  # A subclass of text or number.
            return str.__str__(value) if isinstance(value, str) else int(value)
        if isinstance(value, AS_TEXT):
            return str(value)
        if isinstance(value, (bytes, bytearray, memoryview)):
            return base64.b64encode(value).decode('ascii')
        return self._container(value, place)

    def _container(self, value: Any, place: tuple[str, ...]) -> Any:
        if id(value) in self.around:
            raise SchemaError(_text(place), 'contains itself')
        if len(place) > self.limits.depth:
            raise SchemaError(_text(place), f'more than {self.limits.depth} levels')
        self.around.add(id(value))
        try:
            return self._inside(value, place)
        finally:
            self.around.discard(id(value))

    def _inside(self, value: Any, place: tuple[str, ...]) -> Any:
        if isinstance(value, Mapping):
            return self._object(value, place)
        if isinstance(value, (list, tuple, deque)):
            return [item if type(item) in SCALARS else self.convert(item, (*place, str(number)))
                    for number, item in enumerate(value)]
        if isinstance(value, Set):  # A set has no order. The same set has to give the same text.
            return sorted((self.convert(item, (*place, '*')) for item in value), key=dump)
        fields = _fields(value)
        if fields is None:
            raise SchemaError(_text(place), f'a value of the type {type(value).__name__}')
        if not fields:
            self._report(value, place)
        return self._object(fields, place)

    def _object(self, value: Mapping[Any, Any], place: tuple[str, ...]) -> dict[str, Any]:
        named = {name if type(name) is str else _name(name, place): item for name, item in value.items()}
        if len(named) != len(value):
            raise SchemaError(_text(place), 'two names have the same text')
        return {name: item if type(item) in SCALARS else self.convert(item, (*place, name))
                for name, item in sorted(named.items(), key=_first)}

    def _report(self, value: Any, place: tuple[str, ...]) -> None:
        if self.unreadable is None:
            raise SchemaError(_text(place), f'an object of the type {type(value).__name__} that shows no fields')
        self.unreadable.append(_text(place))
