"""Gathers the evidence of a rule: goes through all objects at a path of the inventory and counts what a judge says about them.

The judge is given, because what a value means belongs to the rule and not to the engine.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
import dataclasses
from typing import Any, NamedTuple

from piarun.model import Inventory, Outcome
from piarun.rules.paths import ANY


Names = tuple[str, ...]
# (names of an object, the object) -> (outcome, number of items it stands for). An object can hold several insecure items.
Judge = Callable[[Names, Any], tuple[Outcome, int]]


class Noted(NamedTuple):
    """An object that a reader has to look at, because it is insecure or nobody could tell."""

    names: Names
    outcome: Outcome


@dataclasses.dataclass(frozen=True, slots=True)
class Gathered:
    """numbers: has every outcome. noted: insecure and unknown objects in the order of the inventory."""

    numbers: Mapping[Outcome, int]
    noted: tuple[Noted, ...]


class EvidenceWalk:
    """The objects of one inventory. Every path is walked once, however many rules ask for it."""

    def __init__(self, inventory: Inventory) -> None:
        self._inventory = inventory
        self._known: dict[Names, tuple[tuple[Names, Any], ...]] = {}

    def objects(self, path: Names) -> tuple[tuple[Names, Any], ...]:
        """(names, what is there) for everything at a path. A path that leads nowhere has nothing, and that is no pass."""
        if path not in self._known:
            found: list[tuple[Names, Any]] = [((), self._inventory.tree)]
            for part in path:
                found = [((*names, name), entry) for names, value in found for name, entry in _entries(value, part)]
            self._known[path] = tuple(found)
        return self._known[path]

    def gather(self, path: Names, judge: Judge) -> Gathered:
        """An error of the judge is passed on: then there is no evidence, and nothing looks checked."""
        numbers, noted = dict.fromkeys(Outcome, 0), []
        for names, value in self.objects(path):
            outcome, number = judge(names, value)
            numbers[outcome] += number
            if outcome in (Outcome.INSECURE, Outcome.UNKNOWN):
                noted.append(Noted(names, outcome))
        return Gathered(numbers, tuple(noted))


def _entries(value: Any, part: str) -> Iterator[tuple[str, Any]]:
    """What a part of a path leads to. A list has no names, so evidence about its elements belongs to the object around it."""
    if isinstance(value, Mapping):
        if part == ANY:
            yield from value.items()
        elif part in value:
            yield part, value[part]
