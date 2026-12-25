"""Where something is: provider, account, service and Region, and the resource in it."""
from __future__ import annotations

import dataclasses


GLOBAL = 'global'


@dataclasses.dataclass(frozen=True, slots=True)
class Place:
    """A whole account, a service of it, or a service in one Region.

    service: None means every service. region: GLOBAL for what has no Region, None if every Region is meant or none is known.
    """

    provider: str
    account: str
    service: str | None = None
    region: str | None = None
    partition: str | None = None

    def __post_init__(self) -> None:
        if not self.provider:
            raise ValueError('A place needs a provider')
        if self.region is not None and self.service is None:
            raise ValueError('A Region belongs to a service')

    def covers(self, service: str) -> bool:
        """Whether something that concerns this place also concerns the service."""
        return self.service in (None, service)

    def sort_key(self) -> tuple[str, ...]:
        return self.provider, self.partition or '', self.account, self.service or '', self.region or ''


@dataclasses.dataclass(frozen=True, slots=True)
class ResourceRef:
    """Names one resource. within: names of the resources and groups around it, such as ('vpcs', 'vpc-1')."""

    place: Place
    kind: str
    id: str
    within: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, 'within', tuple(self.within))
        if not self.place.service or not self.place.region:
            raise ValueError('A resource needs a service, and a Region or GLOBAL')

    def sort_key(self) -> tuple[object, ...]:
        return self.place.sort_key(), self.within, self.kind, self.id
