"""Resources and settings in the tree below services.SERVICE, and back.

A collection is an object whose members are objects, such as "buckets". A member with an ARN, a name or an ID is a resource,
and its name in the collection is its ID. Collections can be inside of resources. Everything else is a setting of its Region
or of the account.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from piarun.contracts.checks import SchemaError, typed
from piarun.contracts.json_text import thaw
from piarun.model import GLOBAL, REGIONS, Inventory, Place, Resource, ResourceRef, Setting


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


def _collection(value: Any, path: tuple[str, ...], place: Place) -> list[Resource | Setting]:
    """What is in a collection. Empty if there is no resource in it, because then it is a property or a setting."""
    if not isinstance(value, dict):
        return []
    found = {name: _member(member, (*path, name), place) for name, member in value.items()}
    if not any(found.values()):
        return []
    return [part for name, parts in found.items() for part in parts or [Setting(place, (*path, name), value[name])]]


def _member(member: Any, path: tuple[str, ...], place: Place) -> list[Resource | Setting]:
    """A resource and what is inside of it, or only the latter if the member itself has no name."""
    if not isinstance(member, dict):
        return []
    inside, plain = [], {}
    for field, value in member.items():
        nested = _collection(value, (*path, field), place)
        inside += nested
        if not nested:
            plain[field] = value
    *within, kind, name = path
    if _is_named(member):
        return [*inside, _resource(ResourceRef(place, kind, name, tuple(within)), plain)]
    return [*inside, *(Setting(place, (*path, field), value) for field, value in plain.items())] if inside else []


def _by_region(tree: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(what has no Region, {Region: its fields}). A Region without a name is none."""
    regions = tree.get(REGIONS)
    regional = {name: node for name, node in regions.items() if isinstance(node, dict) and name not in ('', GLOBAL)} \
        if isinstance(regions, dict) else {}
    others = {field: value for field, value in tree.items() if field not in NOT_INVENTORY}
    if regional:
        del others[REGIONS]
    return others, regional


def read_inventory(account: Place, services: dict[str, Any]) -> Iterator[Resource | Setting]:
    for service, tree in services.items():
        if not service:
            raise SchemaError('services', 'a service without a name')
        if tree is not None:
            yield from _read_service(account, service, typed(tree, dict, f'services.{service}'))


def _read_service(account: Place, service: str, tree: dict[str, Any]) -> Iterator[Resource | Setting]:
    others, regional = _by_region(tree)
    everywhere = Place(account.provider, account.account, service, GLOBAL, account.partition)
    yield from _read_fields(everywhere, others)
    for region, fields in regional.items():
        place = Place(account.provider, account.account, service, region, account.partition)
        yield from _read_fields(place, fields) if fields else [Setting(place, ())]
    if regional:
        yield from (Setting(everywhere, (REGIONS, name), node) for name, node in tree[REGIONS].items() if name not in regional)


def _read_fields(place: Place, fields: dict[str, Any]) -> Iterator[Resource | Setting]:
    for field, value in fields.items():
        yield from _collection(value, (field,), place) or [Setting(place, (field,), value)]


def _fields(resource: Resource) -> dict[str, Any]:
    fields = {name: thaw(value) for name, value in resource.properties.items()}
    known = {'name': resource.name, 'arn': resource.arn, 'tags': thaw(resource.tags)}
    fields.update({name: value for name, value in known.items() if value is not None})
    if not _is_named(fields):
        fields['id'] = resource.ref.id
    return fields


def _node(services: dict[str, Any], path: tuple[str, ...]) -> dict[str, Any]:
    node = services
    for name in path:
        node = node.setdefault(name, {})
        if not isinstance(node, dict):
            raise ValueError(f'{".".join(path)}: its place is taken by a property')
    return node


def write_inventory(inventory: Inventory, services: dict[str, Any]) -> None:
    """Put everything at its place in the tree. Two things at one place are an error, because one would be lost."""
    for resource in inventory.resources:
        node, fields = _node(services, resource.ref.names), _fields(resource)
        if node.keys() & fields.keys():
            raise ValueError(f'{resource.ref.kind} {resource.ref.id}: a property has the name of a collection')
        node.update(fields)
    for setting in inventory.settings:
        node = _node(services, (*setting.place.names, *setting.path[:-1]))
        if setting.path and setting.path[-1] in node:
            raise ValueError(f'{".".join(setting.path)}: a setting has the name of something else')
        node.update({name: thaw(setting.value) for name in setting.path[-1:]})
