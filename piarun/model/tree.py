"""The inventory as objects in objects, for everybody who follows a path. It points into the inventory and copies nothing."""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from piarun.model.collected import Resource, Setting


DESCRIBED = ('name', 'arn', 'tags')  # What a resource knows beside its properties.


class Branch(Mapping[str, Any]):
    """A service, a Region, a collection or a resource. Its entries are values, or branches if more follows."""

    __slots__ = ('resource', '_nested')

    def __init__(self) -> None:
        self.resource: Resource | None = None
        self._nested: dict[str, Any] = {}

    def __getitem__(self, name: str) -> Any:
        if name in self._nested:
            return self._nested[name]
        if self.resource is None:
            raise KeyError(name)
        if name in self.resource.properties:
            return self.resource.properties[name]
        if name in DESCRIBED and (value := getattr(self.resource, name)) is not None:
            return value
        raise KeyError(name)

    def __iter__(self) -> Iterator[str]:
        yield from self._nested
        if self.resource is not None:
            yield from (name for name in self.resource.properties if name not in self._nested)
            yield from (name for name in DESCRIBED if name not in self._nested and name not in self.resource.properties
                        and getattr(self.resource, name) is not None)

    def __len__(self) -> int:
        return sum(1 for _ in self)

    def below(self, names: Iterable[str]) -> Branch:
        """The branch at these names, which is created if nothing is there."""
        branch = self
        for name in names:
            entry = branch._nested.setdefault(name, Branch())
            if not isinstance(entry, Branch):
                raise ValueError(f'{name}: a setting is where a resource or another setting is')
            branch = entry
        return branch

    def put(self, names: tuple[str, ...], value: Any) -> None:
        *within, last = names
        branch = self.below(within)
        if last in branch._nested:
            raise ValueError(f'{last}: a setting is where a resource or another setting is')
        branch._nested[last] = value


def grow(resources: Iterable[Resource], settings: Iterable[Setting]) -> Branch:
    """Services, and below them everything at its path."""
    root = Branch()
    for resource in resources:
        root.below(resource.ref.names).resource = resource
    for setting in settings:
        if setting.path:
            root.put((*setting.place.names, *setting.path), setting.value)
        else:
            root.below(setting.place.names)
    return root
