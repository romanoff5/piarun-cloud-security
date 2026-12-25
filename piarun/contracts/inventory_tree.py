"""Resources in the tree below services.SERVICE, and back.

A collection is an object whose members are objects, such as "buckets". A member with an ARN, a name or an ID is a resource,
and its name in the collection is its ID. Collections can be inside of resources. Everything else stays with the carried
fields.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Any

from piarun.contracts.checks import SchemaError, typed
from piarun.contracts.json_text import thaw
from piarun.contracts.paths import REGIONS, resource_path
from piarun.model import GLOBAL, Place, Resource, ResourceRef


NOT_INVENTORY = ('findings', 'filters')
NAMES = ('arn', 'name', 'id')


def _is_named(member: dict[str, Any]) -> bool:
    return any(isinstance(member.get(name), str) and member[name] for name in NAMES)


def _is_tags(value: Any) -> bool:
    return isinstance(value, dict) and all(isinstance(item, str) for item in value.values())


def _resource(ref: ResourceRef, fields: dict[str, Any]) -> Resource:
    known = {name: fields[name] for name in ('name', 'arn') if isinstance(fields.get(name), str)}
    if _is_tags(fields.get('tags')):
        known['tags'] = fields['tags']
    return Resource(ref, properties={name: value for name, value in fields.items() if name not in known}, **known)


def _members(collection: Any, kind: str, place: Place, within: tuple[str, ...]) -> Iterator[Resource]:
    if not isinstance(collection, dict):
        return
    for name, member in collection.items():
        if not isinstance(member, dict):
            continue
        plain = {}
        for field, value in member.items():
            nested = list(_members(value, field, place, (*within, kind, name)))
            yield from nested
            if not nested:
                plain[field] = value
        if _is_named(member):
            yield _resource(ResourceRef(place, kind, name, within), plain)


def _by_region(tree: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(what has no Region, {Region: its fields}). A Region without a name is none."""
    regions = tree.get(REGIONS)
    regional = {name: node for name, node in regions.items() if isinstance(node, dict) and name not in ('', GLOBAL)} \
        if isinstance(regions, dict) else {}
    others = {field: value for field, value in tree.items() if field not in (*NOT_INVENTORY, REGIONS)}
    if isinstance(regions, dict):
        others[REGIONS] = {name: node for name, node in regions.items() if name not in regional}
    return others, regional


def read_resources(account: Place, services: dict[str, Any]) -> Iterator[Resource]:
    for service, tree in services.items():
        if not service:
            raise SchemaError('services', 'a service without a name')
        if tree is None:
            continue
        others, regional = _by_region(typed(tree, dict, f'services.{service}'))
        for region, fields in ((GLOBAL, others), *regional.items()):
            place = Place(account.provider, account.account, service, region, account.partition)
            for field, value in fields.items():
                yield from _members(value, field, place, ())


def _fields(resource: Resource) -> dict[str, Any]:
    fields = {name: thaw(value) for name, value in resource.properties.items()}
    known = {'name': resource.name, 'arn': resource.arn, 'tags': thaw(resource.tags)}
    fields.update({name: value for name, value in known.items() if value is not None})
    if not _is_named(fields):
        fields['id'] = resource.ref.id
    return fields


def write_resources(resources: Iterable[Resource], services: dict[str, Any]) -> None:
    """Put resources at their place in the tree. Two things at one place are an error, because one would be lost."""
    for resource in resources:
        node = services
        for name in resource_path(resource.ref):
            node = node.setdefault(name, {})
            if not isinstance(node, dict):
                raise ValueError(f'{resource.ref.kind} {resource.ref.id}: its place is taken by a property')
        fields = _fields(resource)
        if node.keys() & fields.keys():
            raise ValueError(f'{resource.ref.kind} {resource.ref.id}: a property has the name of a collection')
        node.update(fields)
