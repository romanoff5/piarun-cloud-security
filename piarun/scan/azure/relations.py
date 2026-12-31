"""References between collected Azure objects, within the assessed tenant only.

A relation says what the configuration names. It proves neither network reachability nor effective access.
"""

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from piarun.model import Resource, ResourceRef, Results
from piarun.scan.azure.object_index import Answer, ObjectIndex, RelationStatus
from piarun.scan.azure.relation_specs import RELATIONS, RelationSpec


PRINCIPALS = ('user', 'group', 'service_principal')


@dataclass(frozen=True, slots=True)
class Relation:
    """target_id: as Azure returned it. target: only if resolved."""

    source: ResourceRef
    name: str
    target_id: str
    status: RelationStatus
    target: ResourceRef | None = None

    def sort_key(self) -> tuple[object, ...]:
        return self.source.sort_key(), self.name, self.target_id


def find_relations(tenant_id: str, scopes: Iterable[Results], index: ObjectIndex) -> tuple[Relation, ...]:
    """Every declared reference in the scopes, also those that lead nowhere."""
    specs: dict[str, list[RelationSpec]] = {}
    for spec in RELATIONS:
        specs.setdefault(spec.kind, []).append(spec)
    found = set()
    for resource in (resource for results in scopes for resource in results.inventory.resources):
        for spec in specs.get(resource.ref.kind, ()):
            for record, target_id in _references(resource, spec):
                if spec.directory:
                    answer = _principal(spec, record, target_id, tenant_id, index)
                else:
                    answer = index.arm(target_id, resource.ref.place.account)
                found.add(Relation(resource.ref, spec.name, target_id, *answer))
    return tuple(sorted(found, key=Relation.sort_key))


def _principal(spec: RelationSpec, record: Mapping[str, Any], target_id: str, tenant_id: str, index: ObjectIndex) -> Answer:
    """An object of another directory is never looked for in this one, although an identifier could fit."""
    tenant = record.get(spec.tenant) if spec.tenant else None
    elsewhere = tenant is not None and str(tenant).casefold() != tenant_id.casefold()
    if elsewhere or spec.foreign and record.get(spec.foreign[0]) == spec.foreign[1]:
        return RelationStatus.EXTERNAL, None
    return index.directory(target_id, tenant_id, PRINCIPALS)


def _references(resource: Resource, spec: RelationSpec) -> Iterator[tuple[Mapping[str, Any], str]]:
    """(object that has the identifier, identifier)"""
    *names, leaf = spec.path.split('.')
    for record in _records(resource.properties, names):
        if (value := record.get(leaf)) not in (None, ''):
            yield record, str(value)


def _records(value: Any, names: list[str]) -> Iterator[Mapping[str, Any]]:
    """Objects at a path. A list on the way stands for each of its elements."""
    if isinstance(value, tuple):
        for entry in value:
            yield from _records(entry, names)
    elif isinstance(value, Mapping):
        if names:
            yield from _records(value.get(names[0]), names[1:])
        else:
            yield value
