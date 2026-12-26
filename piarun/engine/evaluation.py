"""The engine: inventory and rules in, findings out."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Sequence
import dataclasses

from piarun.model import GLOBAL, CheckedItem, Evidence, Finding, FrozenMap, Gap, Inventory, Outcome, Place, Resource
from piarun.rules import SERVICE, Rule


Subject = Resource | Place
KeyOf = Callable[[CheckedItem, Inventory], str]


class AssessmentEngine:
    """key_of: gives an item that is an element of a list a name that does not depend on its position, or an empty text."""

    def __init__(self, key_of: KeyOf | None = None) -> None:
        self._key_of = key_of

    def evaluate(self, account: Place, inventory: Inventory, rules: Sequence[Rule]) -> tuple[Finding, ...]:
        """See piarun.engine.contract.Engine."""
        subjects = _by_kind(inventory)
        ordered = sorted(rules, key=lambda rule: (rule.service, rule.id))
        return tuple(self._finding(rule, _subjects(rule, account, subjects), inventory) for rule in ordered)

    def _finding(self, rule: Rule, subjects: Iterable[Subject], inventory: Inventory) -> Finding:
        items, gaps = [], set(inventory.gaps_of(rule.service))
        for part in _decided(rule, subjects, inventory):
            if isinstance(part, Gap):
                gaps.add(part)
            else:
                items.append(self._named(part, inventory))
        return Finding(rule.service, rule.id, rule.level, rule.text, tuple(items), gaps=tuple(gaps))

    def _named(self, item: CheckedItem, inventory: Inventory) -> CheckedItem:
        if self._key_of is None or item.key or item.outcome not in (Outcome.INSECURE, Outcome.UNKNOWN):
            return item
        key = self._key_of(item, inventory)
        return dataclasses.replace(item, key=key) if key else item


def _by_kind(inventory: Inventory) -> dict[tuple[str, str], list[Resource]]:
    """Every resource is looked at once, however many rules ask for it."""
    found: dict[tuple[str, str], list[Resource]] = {}
    for resource in inventory.resources:
        found.setdefault((resource.ref.place.service or '', resource.ref.kind), []).append(resource)
    return found


def _subjects(rule: Rule, account: Place, by_kind: dict[tuple[str, str], list[Resource]]) -> Iterator[Subject]:
    if not rule.kinds or SERVICE in rule.kinds:
        yield Place(account.provider, account.account, rule.service, GLOBAL, account.partition)
    for kind in dict.fromkeys(rule.kinds):
        yield from by_kind.get((rule.service, kind), ())


def _decided(rule: Rule, subjects: Iterable[Subject], inventory: Inventory) -> Iterator[CheckedItem | Gap]:
    """What a rule says about its subjects. If it fails for one, nothing that it said about this one counts."""
    for subject in subjects:
        try:
            parts = list(rule.decide(subject, inventory))
        except Exception as error:
            evidence = Evidence(FrozenMap({'error': type(error).__name__}), rule.id)
            parts = [CheckedItem(subject.ref if isinstance(subject, Resource) else subject, Outcome.UNKNOWN, evidence)]
        yield from parts
