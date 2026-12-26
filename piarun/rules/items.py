"""From the path of a rule to the objects that it checks, and from an object to the values that a condition asks for."""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
import dataclasses
from typing import Any

from piarun.model import GLOBAL, REGIONS, Branch, Inventory, Marker, Place, ResourceRef
from piarun.rules.answers import Undecided
from piarun.rules.paths import ANY, THIS, Path, Text
from piarun.rules.reading import is_missing


Names = tuple[str, ...]
Trail = tuple[Any, ...]  # The value behind each of the names on the way to an object.


def _entries(value: Any, name: str) -> Iterable[tuple[str, Any]]:
    """What a part of a path leads to: one entry, or all of them."""
    if name != ANY:
        found = step(value, name)
        return () if found is Marker.ABSENT else ((name, found),)
    if isinstance(value, Mapping):
        return value.items()
    return ((str(place), element) for place, element in enumerate(value)) if isinstance(value, tuple) else ()


def step(value: Any, name: str) -> Any:
    """The entry of an object, or the element of a list by its position."""
    if isinstance(value, Mapping):
        return value.get(name, Marker.ABSENT)
    if isinstance(value, tuple) and name.isascii() and name.isdigit() and len(name) < 10 and int(name) < len(value):
        return value[int(name)]
    return Marker.ABSENT


def _is_strange(value: Any, name: str) -> bool:
    """A value where an object or list has to be, or a list where the path has the name of an entry."""
    if isinstance(value, tuple):
        return bool(value) and name != ANY and not name.isdigit()
    return not isinstance(value, Mapping) and not is_missing(value)


def below(names: Names, trail: Trail, pattern: Names) -> Iterator[tuple[Names, Trail]]:
    """All objects at the rest of a path. What belongs to a resource further down is left to that resource.

    If a value of the wrong type is in the way, the names end there and are fewer than those of the path.
    """
    if len(names) == len(pattern) or _is_strange(trail[-1], pattern[len(names)]):
        yield names, trail
        return
    for name, value in _entries(trail[-1], pattern[len(names)]):
        if not (isinstance(value, Branch) and value.resource is not None):
            yield from below((*names, name), (*trail, value), pattern)


def way_to(names: Names, inventory: Inventory) -> Trail:
    """The values on the way to something that exists."""
    trail, value = [], inventory.tree
    for name in names:
        value = value[name]
        trail.append(value)
    return tuple(trail)


def leads_somewhere(value: Any, rest: Names) -> bool:
    """Whether a path exists in the results. It does if it ends at an empty object or list, because then nothing is there."""
    if not rest:
        return True
    if rest[0] == ANY and isinstance(value, (Mapping, tuple)) and not value:
        return True
    return any(leads_somewhere(entry, rest[1:]) for _, entry in _entries(value, rest[0]))


def fits(names: Names, pattern: Names) -> bool:
    return len(names) <= len(pattern) and all(part in (ANY, name) for part, name in zip(pattern, names))


def place_of(names: Names, account: Place) -> Place:
    """The service and Region that a path belongs to."""
    regional = len(names) > 2 and names[1] == REGIONS and names[2] not in ('', GLOBAL)
    return Place(account.provider, account.account, names[0], names[2] if regional else GLOBAL, account.partition)


@dataclasses.dataclass(slots=True)
class Item:
    """One object that a rule checks. seen: every value that a condition asked for, by its path from the owner."""

    owner: ResourceRef | Place
    names: Names
    trail: Trail
    pattern: Names
    inventory: Inventory
    seen: dict[str, Any] = dataclasses.field(default_factory=dict)

    @property
    def is_reached(self) -> bool:
        return len(self.names) == len(self.pattern)

    @property
    def account(self) -> Place:
        return self.owner if isinstance(self.owner, Place) else self.owner.place

    @property
    def setting(self) -> str:
        return '.'.join(self.names[len(self.owner.names):])

    def _start(self, parts: Sequence[Text]) -> tuple[Names, Any, Sequence[Text]]:
        """Where a path begins, and the rest of it: at the item, or at the objects that it shares with the path of the rule."""
        first = parts[0].plain or ''
        if first == THIS:
            return self.names, self.trail[-1], parts[1:]
        if first == self.pattern[0] and len(parts) > 1:
            shared = 0
            while shared < min(len(parts), len(self.pattern)) and parts[shared].plain == self.pattern[shared]:
                shared += 1
            return self.names[:shared], self.trail[shared - 1], parts[shared:]
        if len(parts) > 1 and self._is_service(first) and step(self.trail[-1], first) is Marker.ABSENT:
            return (), self.inventory.tree, parts
        return self.names, self.trail[-1], parts

    def _is_service(self, name: str) -> bool:
        return name in self.inventory.tree or any(gap.place.service == name for gap in self.inventory.gaps)

    def _follow(self, path: Path) -> tuple[Names, Any]:
        names, value, rest = self._start(path.parts)
        for part in rest:
            name = part.plain if part.plain is not None else part.filled(self.text_at)
            if name == ANY and part.plain is not None and not (isinstance(value, Mapping) and ANY in value):
                if isinstance(value, (Mapping, tuple)) and value:
                    raise Undecided('a path that means several objects')
                value = Marker.ABSENT
            names, value = (*names, name), step(value, name)
        return names, value

    def look(self, path: Path) -> Any:
        """The value at a path. If it is absent, and a gap elsewhere can be the reason, nobody knows."""
        names, value = self._follow(path)
        inside = names[:len(self.owner.names)] == self.owner.names
        self._note(names[len(self.owner.names):] if inside else names, value)
        if value is Marker.ABSENT and not inside and names:
            place = place_of(names, self.account)
            if any(gap.place.hides(place) for gap in self.inventory.gaps):
                raise Undecided('something else that could not be read')
        return value

    def _note(self, names: Names, value: Any) -> None:
        """A resource or collection is noted with the names of its entries, because it can be large."""
        self.seen['.'.join(names) or THIS] = tuple(value) if isinstance(value, Branch) else value

    def name_at(self, path: Path) -> str | None:
        """The name of the object if the path ends with it: security_groups.id asks for the name, security_groups.id. not."""
        last = self.pattern[-1] if path.parts[-1].plain == THIS and len(path.parts) == 1 else path.parts[-1].plain
        return None if path.whole or last != ANY else self._follow(path)[0][-1]

    def text_at(self, path: Path) -> Any:
        """What _GET_VALUE_AT_ stands for: a value, or the name of an object."""
        value = self.look(path)
        if is_missing(value):
            raise Undecided('no value to compare with')
        return self.name_at(path) or value if isinstance(value, Mapping) else value
