"""Collected Azure resources in the tree of a report, read by their declared kinds.

The general reader of schema 1 takes every object with an ID for a resource, also one inside of a property, such as the
private endpoint of a connection. Rules need the resources as they were collected.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

from piarun.contracts.checks import typed
from piarun.model import GLOBAL, REGIONS, Place, Resource, ResourceRef


SUBSCRIPTIONS = 'subscriptions'
NOT_INVENTORY = ('findings', 'filters', REGIONS)


def read_scopes(payload: Mapping[str, Any], kinds: Mapping[str, frozenset[str]]) -> Iterator[Resource]:
    """Resources with the subscription or the tenant as their account. kinds: {service: names of its collections}"""
    for service, tree in payload['services'].items():
        known = kinds.get(service, frozenset())
        regions = {GLOBAL: {name: node for name, node in (tree or {}).items() if name not in NOT_INVENTORY},
                   **typed((tree or {}).get(REGIONS, {}), dict, f'services.{service}.{REGIONS}')}
        for region, node in regions.items():
            place = Place('azure', payload['account_id'], service, region, payload.get('partition'))
            yield from _in_region(typed(node, dict, f'services.{service}.{REGIONS}'), place, known)


def _in_region(node: dict[str, Any], place: Place, known: frozenset[str]) -> Iterator[Resource]:
    for account, inside in typed(node.get(SUBSCRIPTIONS, {}), dict, SUBSCRIPTIONS).items():
        of_account = Place(place.provider, account, place.service, place.region, place.partition)
        yield from _collections(typed(inside, dict, SUBSCRIPTIONS), of_account, (), known)
    yield from _collections(node, place, (), known)


def _collections(node: dict[str, Any], place: Place, within: tuple[str, ...], known: frozenset[str]) -> Iterator[Resource]:
    for kind in sorted(known & node.keys()):
        for name, fields in typed(node[kind], dict, kind).items():
            yield from _resource(typed(fields, dict, kind), ResourceRef(place, kind, name, within), known)


def _resource(fields: dict[str, Any], ref: ResourceRef, known: frozenset[str]) -> Iterator[Resource]:
    values = {name: value for name, value in fields.items() if name not in known}
    display, name, tags = values.get('displayName'), values.get('name'), values.get('tags')
    if display is not None and name == display:
        del values['name']  # It was added for readers that know only this field.
    shown = display if isinstance(display, str) else name
    yield Resource(ref, name=shown if isinstance(shown, str) else None, tags=tags if isinstance(tags, dict) else None,
                   properties=values)
    yield from _collections(fields, ref.place, (*ref.within, ref.kind, ref.id), known)
