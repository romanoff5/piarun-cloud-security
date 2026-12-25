"""What a collection brought: resources, and gaps where something could not be read."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
import dataclasses
import enum
from typing import Any

from piarun.model.place import Place, ResourceRef
from piarun.model.values import FrozenMap, freeze


@dataclasses.dataclass(frozen=True, slots=True)
class Resource:
    """One collected object. A name, ARN or tags of None were not collected; empty tags mean that there are none."""

    ref: ResourceRef
    name: str | None = None
    arn: str | None = None
    tags: Mapping[str, str] | None = None
    properties: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for field in ('tags', 'properties'):
            object.__setattr__(self, field, freeze(getattr(self, field), f'{self.ref.kind}.{self.ref.id}.{field}'))


class GapStatus(enum.Enum):
    DENIED = 'denied'
    UNSUPPORTED = 'unsupported'
    FAILED = 'failed'
    PARTIAL = 'partial'


@dataclasses.dataclass(frozen=True, slots=True)
class Gap:
    """Something that should have been read and was not. An empty answer of the provider is no gap."""

    place: Place
    status: GapStatus
    reason: str
    operation: str | None = None

    def __post_init__(self) -> None:
        if not self.reason:
            raise ValueError('A gap needs a reason code')

    def sort_key(self) -> tuple[object, ...]:
        return self.place.sort_key(), self.status.value, self.reason, self.operation or ''


@dataclasses.dataclass(frozen=True, slots=True)
class Inventory:
    """Resources and gaps of an account. Their order has no meaning and is always the same."""

    resources: tuple[Resource, ...] = ()
    gaps: tuple[Gap, ...] = ()

    def __post_init__(self) -> None:
        resources = tuple(sorted(self.resources, key=lambda resource: resource.ref.sort_key()))
        for one, two in zip(resources, resources[1:]):
            if one.ref == two.ref:
                raise ValueError(f'Collected twice: {one.ref.kind} {one.ref.id}')
        object.__setattr__(self, 'resources', resources)
        object.__setattr__(self, 'gaps', tuple(sorted(set(self.gaps), key=Gap.sort_key)))

    @classmethod
    def of(cls, collected: Iterable[Resource | Gap]) -> Inventory:
        """Build an inventory from the mixed stream of a provider."""
        parts = tuple(collected)
        return cls(tuple(part for part in parts if isinstance(part, Resource)),
                   tuple(part for part in parts if isinstance(part, Gap)))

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
