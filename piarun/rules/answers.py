"""Answers of conditions: met, not met, or unknown, and why (docs/pci/RULE-FORMAT.md)."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
import enum
from typing import NamedTuple


class Truth(enum.Enum):
    MET = 'met'
    NOT_MET = 'not met'
    UNKNOWN = 'unknown'


class Answer(NamedTuple):
    """why: the reason of an unknown answer, in words that never contain an observed value."""

    truth: Truth
    why: str = ''


class Undecided(Exception):
    """An operator cannot answer. The message is the reason, and never contains an observed value."""


def answer_of(met: bool) -> Answer:
    return Answer(Truth.MET if met else Truth.NOT_MET)


def _first(parts: Iterable[Answer], decisive: Truth, otherwise: Truth) -> Answer:
    """The decisive answer if a part gives it. Parts after it are not asked."""
    unknown = None
    for part in parts:
        if part.truth is decisive:
            return Answer(decisive)
        if part.truth is Truth.UNKNOWN and unknown is None:
            unknown = part
    return unknown or Answer(otherwise)


def all_of(parts: Iterable[Answer]) -> Answer:
    """Met if all parts are. One that is not met decides, whatever is unknown."""
    return _first(parts, Truth.NOT_MET, Truth.MET)


def any_of(parts: Iterable[Answer]) -> Answer:
    """Met if one part is, whatever is unknown."""
    return _first(parts, Truth.MET, Truth.NOT_MET)


def turned(part: Answer) -> Answer:
    if part.truth is Truth.UNKNOWN:
        return part
    return answer_of(part.truth is Truth.NOT_MET)


def _attempts(elements: Iterable[object], holds: Callable[..., bool]) -> Iterator[Answer]:
    for element in elements:
        try:
            yield answer_of(holds(element))
        except Undecided as reason:
            yield Answer(Truth.UNKNOWN, str(reason))


def any_element(elements: Iterable[object], holds: Callable[..., bool]) -> bool:
    """Whether it holds for an element. Undecided if only an element that cannot be read could make the difference."""
    found = any_of(_attempts(elements, holds))
    if found.truth is Truth.UNKNOWN:
        raise Undecided(found.why)
    return found.truth is Truth.MET
