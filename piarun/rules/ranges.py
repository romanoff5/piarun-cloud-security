"""Lists of address ranges that rules compare with: files of the product, and those that a user gives with an option.

A file has "prefixes" and "ipv6_prefixes" with objects like {"ip_prefix": "192.0.2.0/24", "region": ...}, or it names another
file as "source" and "conditions" for its entries.
"""
from __future__ import annotations

from collections.abc import Mapping
import datetime
import json
from typing import Any

from piarun.rules.addresses import Ranges
from piarun.rules.answers import Truth, Undecided, all_of, any_of, turned
from piarun.rules.files import RuleError, RuleFolder
from piarun.rules.macros import RANGES
from piarun.rules.operators import ask


ADDRESS_FIELDS = ('ip_prefix', 'ipv6_prefix')
SOURCES = 5  # How many files may stand behind each other.
Entry = Mapping[str, Any]


def _holds(condition: Any, entry: Entry, now: datetime.datetime, file: str) -> Any:
    """The answer of a condition about a field of an entry."""
    if not isinstance(condition, list):
        raise RuleError(file, 'a condition is not a list')
    if not condition or condition[0] == 'and':
        return all_of([_holds(part, entry, now, file) for part in condition[1:]])
    if condition[0] == 'or':
        return any_of([_holds(part, entry, now, file) for part in condition[1:]])
    if condition[0] == 'not' and len(condition) == 2:
        return turned(_holds(condition[1], entry, now, file))
    if len(condition) != 3 or not all(isinstance(text, str) for text in condition[:2]):
        raise RuleError(file, 'a condition needs a path, an operator and a value')
    return ask(condition[1], entry.get(condition[0]), condition[2], now)


class RangeFiles:
    """given: lists that do not come from a file of the product, by the name that rules use, such as ip-ranges-from-args."""

    def __init__(self, files: RuleFolder, given: Mapping[str, Any], now: datetime.datetime) -> None:
        self._files, self._given, self._now = files, given, now
        self._known: dict[tuple[str, str], Ranges] = {}

    def named(self, text: str, file: str) -> Ranges | None:
        """The ranges that an expected value names, or None if it is something else."""
        found = RANGES.fullmatch(text)
        if not found:
            return None
        name, conditions = found[1].strip(), found[2].strip()
        if (name, conditions) not in self._known:
            try:
                wanted = json.loads(conditions)
            except (ValueError, RecursionError):
                raise RuleError(file, 'the conditions for address ranges are no JSON') from None
            if not isinstance(wanted, list):
                raise RuleError(file, 'the conditions for address ranges are no list')
            self._known[name, conditions] = self._ranges(name, wanted)
        return self._known[name, conditions]

    def _ranges(self, name: str, wanted: list[Any]) -> Ranges:
        texts = []
        for entry in self._chosen(self._entries(name), ['and', *wanted], name):
            texts += [entry[field] for field in ADDRESS_FIELDS if field in entry]
        try:
            return Ranges(texts)
        except Undecided as reason:
            raise RuleError(name, f'has an entry that is {reason}') from None

    def _chosen(self, entries: list[Entry], condition: Any, name: str) -> list[Entry]:
        """An entry that nobody can judge would be left out silently, so it is an error."""
        answers = [_holds(condition, entry, self._now, name).truth for entry in entries]
        if Truth.UNKNOWN in answers:
            raise RuleError(name, 'a condition cannot be decided for every entry')
        return [entry for entry, truth in zip(entries, answers) if truth is Truth.MET]

    def _entries(self, name: str, depth: int = 0) -> list[Entry]:
        content = self._given[name] if name in self._given else self._files.read(name)
        if depth > SOURCES or not isinstance(content, Mapping):
            raise RuleError(name, 'is no list of address ranges')
        if 'source' in content:
            return self._chosen(self._entries(str(content['source']), depth + 1), content.get('conditions') or [], name)
        entries = [*(content.get('prefixes') or ()), *(content.get('ipv6_prefixes') or ())]
        if not all(isinstance(entry, Mapping) for entry in entries):
            raise RuleError(name, 'has an entry that is no object')
        return entries
