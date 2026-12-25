"""Observed values: what a provider's API can answer, made unchangeable."""
from __future__ import annotations

from collections.abc import Iterator, Mapping
import datetime
import enum
import math
from typing import Any


class Marker(enum.Enum):
    """Says something about a value instead of giving it."""

    ABSENT = 'absent'    # The provider answered, and the value was not in the answer.
    PRESENT = 'present'  # There is a value, and it is a secret.


class SecretError(ValueError):
    """A secret value was about to be stored."""


class Secret:
    """A value that a collector marked as secret. It can be asked whether there is one, and nothing else."""

    __slots__ = ('presence',)

    def __init__(self, value: object) -> None:
        self.presence = Marker.ABSENT if value is None else Marker.PRESENT

    def __repr__(self) -> str:
        return f'Secret({self.presence.value})'


class FrozenMap(Mapping[str, Any]):
    """A mapping that cannot be changed. Create it with freeze(), which also freezes what is inside."""

    __slots__ = ('_items',)
    _items: dict[str, Any]

    def __init__(self, items: Mapping[str, Any] | None = None) -> None:
        object.__setattr__(self, '_items', dict(items or {}))

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError('A FrozenMap cannot be changed')

    def __delattr__(self, name: str) -> None:
        raise AttributeError('A FrozenMap cannot be changed')

    def __getitem__(self, key: str) -> Any:
        return self._items[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __hash__(self) -> int:
        return hash(frozenset(self._items.items()))

    def __repr__(self) -> str:
        return f'FrozenMap({self._items!r})'

    def __reduce__(self) -> tuple[Any, ...]:
        return FrozenMap, (self._items,)


def _scalar(value: object, where: str) -> Any:
    if isinstance(value, Secret):
        raise SecretError(f'{where}: a secret may only be stored as present or absent')
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f'{where}: not a finite number')
    if isinstance(value, datetime.datetime) and value.tzinfo is None:
        raise ValueError(f'{where}: a time without a time zone')
    if value is None or isinstance(value, (str, bool, int, float, datetime.datetime, Marker)):
        return value
    raise TypeError(f'{where}: {type(value).__name__} is not an observed value')


def freeze(value: object, where: str = 'value') -> Any:
    """An unchangeable copy. Errors name the place, never the value, because a value may be sensitive."""
    if isinstance(value, FrozenMap):
        return value
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise TypeError(f'{where}: a name is not text')
        return FrozenMap({key: freeze(item, f'{where}.{key}') for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(item, f'{where}[{number}]') for number, item in enumerate(value))
    return _scalar(value, where)
