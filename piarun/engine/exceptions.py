"""Exceptions: insecure items that the user has accepted. They leave the list of insecure items and do not become secure.

An entry is the path of an item, or its path, a space and its key. With a key, the key decides, because the position in a list
can change. An entry without a key names a position; if the item has a key, nobody can say whether it is still the same one.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
import dataclasses
import re

from piarun.model import CheckedItem, Finding, Inventory, Marker


Accepted = Mapping[str, Mapping[str, Iterable[str]]]  # {service: {rule ID: entries}}
KEY = re.compile(r'(.+) (k[0-9]+:\S+)', re.DOTALL)
POSITION = re.compile(r'[0-9]+')


def path_of(item: CheckedItem) -> str:
    """The path that exception files and reports use."""
    return '.'.join((*item.resource.names, *filter(None, (item.setting,))))


def _step(value: object, rest: str) -> tuple[str, object, bool] | None:
    """(name, what is there, whether the name is a position) for the beginning of a path. A name can contain dots."""
    if isinstance(value, Mapping):
        name = max((name for name in value if rest == name or rest.startswith(name + '.')), key=len, default=None)
        return None if name is None else (name, value[name], False)
    name = rest.partition('.')[0]
    if isinstance(value, tuple) and POSITION.fullmatch(name):
        return name, value[int(name)] if int(name) < len(value) else Marker.ABSENT, True
    return None


def _same_place(item: CheckedItem, inventory: Inventory) -> re.Pattern[str]:
    """Paths that lead to the same place, whatever the positions in lists are. All other names have to be the same."""
    value = _resource(item, inventory)
    done, rest = re.escape('.'.join(item.resource.names)), item.setting
    while rest and (found := _step(value, rest)):
        name, value, is_position = found
        done += r'\.' + (POSITION.pattern if is_position else re.escape(name))
        rest = rest[len(name) + 1:]
    return re.compile(done + (r'\.' + re.escape(rest) if rest else ''))


def _resource(item: CheckedItem, inventory: Inventory) -> object:
    value: object = inventory.tree
    for name in item.resource.names:
        value = value.get(name) if isinstance(value, Mapping) else None
    return value


@dataclasses.dataclass(frozen=True, slots=True)
class Entries:
    """The entries for one rule. An exception names a path, and beside it the same path with a key if there is one."""

    paths: frozenset[str]
    by_key: Mapping[str, tuple[str, ...]]
    with_key: frozenset[str]

    @classmethod
    def of(cls, entries: Iterable[str]) -> Entries:
        paths, by_key = set(), {}
        for entry in entries:
            if found := KEY.fullmatch(entry):
                by_key[found[2]] = (*by_key.get(found[2], ()), found[1])
            else:
                paths.add(entry)
        return cls(frozenset(paths), by_key, frozenset(path for known in by_key.values() for path in known))

    def name(self, item: CheckedItem, inventory: Inventory) -> bool:
        """Whether an entry with the key of the item is about its place."""
        known = self.by_key.get(item.key, ()) if item.key else ()
        return bool(known) and any(map(_same_place(item, inventory).fullmatch, known))

    def accept(self, item: CheckedItem, inventory: Inventory) -> bool:
        path = path_of(item)
        return self.name(item, inventory) or path in self.paths and not (item.key and path in self.with_key)


def _entries(finding: Finding, accepted: Accepted) -> Entries:
    return Entries.of(accepted.get(finding.service, {}).get(finding.rule_id, ()))


def accept(findings: Iterable[Finding], accepted: Accepted, inventory: Inventory) -> tuple[Finding, ...]:
    """The findings with accepted items set apart. An entry that fits no insecure item changes nothing."""
    return tuple(_without_accepted(finding, _entries(finding, accepted), inventory) for finding in findings)


def _without_accepted(finding: Finding, entries: Entries, inventory: Inventory) -> Finding:
    chosen = {id(item) for item in finding.flagged if entries.accept(item, inventory)}
    if not chosen:
        return finding
    parts = {kept: tuple(item for item in finding.items if (id(item) not in chosen) is kept) for kept in (True, False)}
    return dataclasses.replace(finding, items=parts[True], excepted=(*finding.excepted, *parts[False]))


def uncertain(finding: Finding, accepted: Accepted, inventory: Inventory) -> tuple[CheckedItem, ...]:
    """Accepted items that only a position in a list connects with their exception. The user should look at them again."""
    entries = _entries(finding, accepted)
    return tuple(item for item in finding.excepted if item.key and not entries.name(item, inventory))
