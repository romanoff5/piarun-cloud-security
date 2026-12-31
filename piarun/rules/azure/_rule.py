"""Rule and evidence utilities for the Azure Public inventory contract."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
import re
from typing import Any

from piarun.model import CheckedItem, Evidence, Inventory, Level, Outcome, Place, Resource, RuleText


Subject = Resource | Place
Decision = Callable[[Resource, Inventory], Iterable[CheckedItem]]

_ARM_ID = re.compile(r"(?:/(?!\.{1,2}(?:/|$))[A-Za-z0-9._~()+-]+)+")
_OBJECT_ID = re.compile(r"[A-Za-z0-9._~+=()/-]+")


@dataclass(frozen=True, slots=True)
class AzureRule:
    id: str
    service: str
    level: Level
    kinds: tuple[str, ...]
    text: RuleText
    evaluate: Decision

    def decide(self, subject: Subject, inventory: Inventory) -> Iterable[CheckedItem]:
        if isinstance(subject, Resource):
            yield from self.evaluate(subject, inventory)


def field(resource: Resource, path: str) -> Any:
    return nested(resource.properties, path)


def nested(value: Any, path: str) -> Any:
    for key in path.split('.'):
        if not isinstance(value, Mapping):
            return None
        value = value.get(key)
    return value


def enum(value: object, *known: str) -> str | None:
    return value if isinstance(value, str) and value in known else None


def boolean(value: object) -> bool | None:
    return value if type(value) is bool else None


def arm_id(value: object) -> str | None:
    return value if isinstance(value, str) and _ARM_ID.fullmatch(value) else None


def object_id(value: object) -> str | None:
    return value if isinstance(value, str) and _OBJECT_ID.fullmatch(value) else None


def sequence(value: Any, convert: Callable[[object], Any]) -> tuple | None:
    if not isinstance(value, tuple):
        return None
    entries = tuple(convert(entry) for entry in value)
    return entries if None not in entries else None


def observed(value: bool | None) -> Outcome:
    if value is None:
        return Outcome.UNKNOWN
    return Outcome.SECURE if value else Outcome.INSECURE


def item(resource: Resource, operation: str, outcome: Outcome, values: Mapping[str, Any],
         *, key: str = '') -> CheckedItem:
    return CheckedItem(resource.ref, outcome, Evidence(values, operation), key=key)


def operation_unread(inventory: Inventory, resource: Resource, operation: str,
                     parent: str | None = None) -> bool:
    place = resource.ref.place
    return any(gap.place.account == place.account and gap.place.hides(place)
               and _operation_matches(gap.operation, operation, parent)
               for gap in inventory.gaps_of(place.service or ''))


def _operation_matches(label: str | None, operation: str, parent: str | None) -> bool:
    if not label or label.casefold() == operation:
        return True
    if parent is None:
        return label.casefold().startswith(f'{operation}:')
    return label.casefold() == f'{operation}:{parent}'.casefold()


def at_id(inventory: Inventory, resource: Resource, kind: str, identity: str | None) -> Resource | None:
    if identity is None:
        return None
    matches = tuple(candidate for candidate in related(inventory, resource, kind)
                    if candidate.ref.id.casefold() == identity.casefold())
    return matches[0] if len(matches) == 1 else None


def related(inventory: Inventory, resource: Resource, kind: str) -> Iterable[Resource]:
    place = resource.ref.place
    return (candidate for candidate in inventory.of_kind(place.service or '', (kind,))
            if candidate.ref.place.account == place.account)


def children(inventory: Inventory, resource: Resource, kind: str) -> Iterable[Resource]:
    within = (*resource.ref.within, resource.ref.kind, resource.ref.id)
    return (candidate for candidate in related(inventory, resource, kind)
            if candidate.ref.within == within)
