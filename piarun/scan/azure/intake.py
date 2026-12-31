"""Turns the stream of one tenant or subscription into its inventory, without losing or guessing evidence."""

from collections.abc import Iterator
from dataclasses import dataclass, field, replace

from piarun.model import FrozenMap, Gap, GapStatus, Inventory, Place, Resource
from piarun.scan.azure.catalogue import ENTRA


_Key = tuple[str, str, tuple[str, ...], str]


@dataclass(slots=True)
class Intake:
    """scope: the whole tenant or subscription that everything in the stream has to belong to.

    Its own gaps name no operation. Rules read a gap without one as "any read may be missing", and one with a name that
    they do not know as unrelated.
    """

    scope: Place
    services: frozenset[str]
    _found: dict[_Key, Resource] = field(default_factory=dict, init=False)
    _disputed: dict[_Key, list[Resource]] = field(default_factory=dict, init=False)
    _gaps: list[Gap] = field(default_factory=list, init=False)

    def add(self, item: Resource | Gap) -> None:
        if not self._belongs(item.ref.place if isinstance(item, Resource) else item.place):
            self.fail('azure_evidence_scope_mismatch')
        elif isinstance(item, Gap):
            self._gaps.append(item)
        else:
            self._add_resource(item)

    def fail(self, reason: str) -> None:
        """The stream cannot be trusted to be whole. What it brought so far stays."""
        self._gaps.append(Gap(self.scope, GapStatus.FAILED, reason))

    @property
    def disputed(self) -> tuple[Resource, ...]:
        """Every observation of a resource that two reads describe differently. None of them is in the inventory."""
        return tuple(resource for key in sorted(self._disputed) for resource in self._disputed[key])

    def inventory(self) -> Inventory:
        return Inventory(tuple(self._found.values()), (*self._gaps, *self._dispute_gaps()))

    def _belongs(self, place: Place) -> bool:
        return (place.provider == self.scope.provider and place.partition == self.scope.partition
                and place.account.casefold() == self.scope.account.casefold()
                and (place.service is None or place.service in self.services))

    def _add_resource(self, resource: Resource) -> None:
        """Nested management groups can list one role definition twice. That is one resource."""
        key = _key(resource)
        if key in self._disputed:
            self._disputed[key].append(resource)
        elif (known := self._found.get(key)) is None:
            self._found[key] = resource
        elif _content(known) == _content(resource):
            self._found[key] = min(known, resource, key=lambda one: one.ref.sort_key())
        else:
            self._disputed[key] = [self._found.pop(key), resource]

    def _dispute_gaps(self) -> Iterator[Gap]:
        for service in sorted({key[0] for key in self._disputed}):
            yield Gap(replace(self.scope, service=service), GapStatus.PARTIAL, 'azure_conflicting_observations')


def _key(resource: Resource) -> _Key:
    """ARM identifiers do not distinguish case. Identifiers of Microsoft Graph can."""
    ref = resource.ref
    service = ref.place.service or ''
    if service == ENTRA:
        return service, ref.kind, ref.within, ref.id
    return service, ref.kind, tuple(name.casefold() for name in ref.within), ref.id.casefold()


def _content(resource: Resource) -> tuple[object, ...]:
    """Everything but the spelling of the identifier."""
    values = {name: value for name, value in resource.properties.items() if name != 'id'}
    return resource.ref.place.region, resource.name, resource.tags, FrozenMap(values)
