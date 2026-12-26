"""What a provider hands over: resources, settings that belong to no resource, and gaps where something could not be read."""
from __future__ import annotations

from collections.abc import Mapping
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


@dataclasses.dataclass(frozen=True, slots=True)
class Setting:
    """A value of an account or Region itself, such as a password policy.

    path: names from the place to the value. They lead through a resource if something in a group of its resources is none.
    An empty path says that the place was read and has nothing.
    """

    place: Place
    path: tuple[str, ...]
    value: Any = FrozenMap()

    def __post_init__(self) -> None:
        object.__setattr__(self, 'path', tuple(self.path))
        object.__setattr__(self, 'value', freeze(self.value, '.'.join(self.path)))
        if not self.place.service or not self.place.region:
            raise ValueError('A setting needs a service, and a Region or GLOBAL')
        if not self.path and self.value != FrozenMap():
            raise ValueError('A value needs a name')

    def sort_key(self) -> tuple[object, ...]:
        return self.place.sort_key(), self.path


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
