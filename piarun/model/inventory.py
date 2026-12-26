"""Everything that one collection brought."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
import dataclasses
from typing import Any, NamedTuple

from piarun.model.collected import Gap, Resource, Setting
from piarun.model.place import Place
from piarun.model.tree import Branch, grow
from piarun.model.values import Marker


class Seen(NamedTuple):
    """What an inventory says about a value: Marker.ABSENT if it is not there, and the gaps that could be the reason."""

    value: Any
    gaps: tuple[Gap, ...] = ()


@dataclasses.dataclass(frozen=True, slots=True)
class Inventory:
    """Resources, settings and gaps of an account. Their order has no meaning and is always the same."""

    resources: tuple[Resource, ...] = ()
    gaps: tuple[Gap, ...] = ()
    settings: tuple[Setting, ...] = ()
    _tree: Branch | None = dataclasses.field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        resources = tuple(sorted(self.resources, key=lambda resource: resource.ref.sort_key()))
        for one, two in zip(resources, resources[1:]):
            if one.ref == two.ref:
                raise ValueError(f'Collected twice: {one.ref.kind} {one.ref.id}')
        settings = tuple(sorted(self.settings, key=Setting.sort_key))
        for one, two in zip(settings, settings[1:]):
            if one.place == two.place and one.path == two.path[:len(one.path)]:
                raise ValueError(f'Collected twice: {".".join(two.path)}')
        object.__setattr__(self, 'resources', resources)
        object.__setattr__(self, 'settings', settings)
        object.__setattr__(self, 'gaps', tuple(sorted(set(self.gaps), key=Gap.sort_key)))

    @classmethod
    def of(cls, collected: Iterable[Resource | Setting | Gap]) -> Inventory:
        """Build an inventory from the mixed stream of a provider."""
        parts = tuple(collected)
        return cls(tuple(part for part in parts if isinstance(part, Resource)),
                   tuple(part for part in parts if isinstance(part, Gap)),
                   tuple(part for part in parts if isinstance(part, Setting)))

    @property
    def is_complete(self) -> bool:
        return not self.gaps

    def of_kind(self, service: str, kinds: Iterable[str]) -> tuple[Resource, ...]:
        wanted = frozenset(kinds)
        return tuple(resource for resource in self.resources
                     if resource.ref.place.service == service and resource.ref.kind in wanted)

    def gaps_of(self, service: str) -> tuple[Gap, ...]:
        """Gaps that leave claims about a service open: its own in any Region, and those of the whole account."""
        return tuple(gap for gap in self.gaps if gap.place.covers(service))

    @property
    def tree(self) -> Branch:
        """Everything at its path, from the services down. Made once, when somebody asks; it follows from the other fields."""
        if self._tree is None:
            object.__setattr__(self, '_tree', grow(self.resources, self.settings))
        assert self._tree is not None
        return self._tree

    def look_up(self, place: Place, *path: str) -> Seen:
        """The value at a path below a service in a Region. An absent value without a gap is known to be absent."""
        value: Any = self.tree
        for name in (*place.names, *path):
            value = value.get(name, Marker.ABSENT) if isinstance(value, Mapping) else Marker.ABSENT
        if value is not Marker.ABSENT:
            return Seen(value)
        return Seen(value, tuple(gap for gap in self.gaps if gap.place.hides(place)))
