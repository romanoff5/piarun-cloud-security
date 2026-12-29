"""Project the stable Kubernetes discovery formats onto requested API resources."""

from __future__ import annotations

from collections.abc import Callable, Collection
from dataclasses import dataclass
from typing import Any

from piarun.providers.kubernetes.capabilities import Scope


class InvalidDiscovery(ValueError):
    """The document cannot establish the indicated capabilities."""


@dataclass(frozen=True, slots=True)
class GroupOffer:
    stable: bool
    resources: dict[str, dict] | None = None  # None means request the unaggregated listing if stable is served.


_VERBS = frozenset({'create', 'delete', 'deletecollection', 'get', 'list', 'patch', 'update', 'watch'})


def group_catalog(document: dict, core: bool, wanted: Collection[str]) -> tuple[bool, dict[str, dict]]:
    # Legacy discovery can omit the v1 envelope version, notably on /api.
    shape = document.get('apiVersion', 'v1'), document.get('kind')
    if shape == ('apidiscovery.k8s.io/v2', 'APIGroupDiscoveryList'):
        return True, _indexed(document.get('items'), lambda entry: _group_name(entry, core), wanted)
    if core and shape == ('v1', 'APIVersions'):
        return False, {'': document}
    if not core and shape == ('v1', 'APIGroupList'):
        return False, _indexed(document.get('groups'), lambda entry: entry.get('name'), wanted)
    raise InvalidDiscovery


def _group_name(entry: dict, core: bool) -> object:
    metadata = entry.get('metadata', {})
    if not isinstance(metadata, dict):
        raise InvalidDiscovery
    return metadata.get('name', '' if core else None)


def group_offer(entry: dict, group: str, *, aggregated: bool, wanted: Collection[str]) -> GroupOffer:
    if not aggregated and group == '':
        return GroupOffer('v1' in _strings(entry.get('versions')))
    version_list = entry.get('versions', []) if aggregated else entry.get('versions')
    versions = _indexed(version_list, lambda version: version.get('version'), {'v1'})
    stable = versions.get('v1')
    if stable is None:
        return GroupOffer(False)
    if not aggregated:
        if stable.get('groupVersion') != group_version(group):
            raise InvalidDiscovery
        return GroupOffer(True)
    if stable.get('freshness') != 'Current':
        return GroupOffer(True)
    try:
        entries = _indexed(stable.get('resources', []), lambda resource: resource.get('resource'), wanted)
    except InvalidDiscovery:
        return GroupOffer(True)
    return GroupOffer(True, entries)


def resource_list(document: dict, group: str, wanted: Collection[str]) -> dict[str, dict]:
    shape = document.get('apiVersion', 'v1'), document.get('kind'), document.get('groupVersion')
    if shape != ('v1', 'APIResourceList', group_version(group)):
        raise InvalidDiscovery
    return _indexed(document.get('resources'), lambda resource: resource.get('name'), wanted)


def group_version(group: str) -> str:
    return f'{group}/v1' if group else 'v1'


def advertised(entry: dict, *, aggregated: bool) -> tuple[Scope, frozenset[str]]:
    scope = entry.get('scope')
    if not aggregated:
        namespaced = entry.get('namespaced')
        if not isinstance(namespaced, bool):
            raise InvalidDiscovery
        scope = 'Namespaced' if namespaced else 'Cluster'
    if scope not in ('Namespaced', 'Cluster'):
        raise InvalidDiscovery
    # Keep recognized advertised verbs as evidence, never as grants or executable operations.
    return Scope(scope), frozenset(_strings(entry.get('verbs'))) & _VERBS


def _strings(values: Any) -> list[str]:
    if not isinstance(values, list) or not all(isinstance(value, str) and value for value in values):
        raise InvalidDiscovery
    return values


def _indexed(entries: Any, key: Callable[[dict], object], wanted: Collection[str]) -> dict[str, dict]:
    if not isinstance(entries, list):
        raise InvalidDiscovery
    found = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise InvalidDiscovery
        name = key(entry)
        if not isinstance(name, str):
            raise InvalidDiscovery
        if name in wanted:
            if name in found:
                raise InvalidDiscovery
            found[name] = entry
    return found
