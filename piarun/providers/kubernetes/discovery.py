"""Negotiate stable API discovery with the authenticated, bounded Kubernetes session."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import partial
import json
from types import MappingProxyType
from typing import TYPE_CHECKING

from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, Capability, CapabilityState, RESOURCE_SCOPES
from piarun.providers.kubernetes.discovery_formats import (
    InvalidDiscovery, advertised, group_catalog, group_offer, resource_list,
)
from piarun.providers.kubernetes.rbac import version_path

if TYPE_CHECKING:
    from kubernetes.aio.client import ApiClient

    from piarun.providers.kubernetes.session import KubernetesSession


_JSON = 'application/json'
_ACCEPT = 'application/json;g=apidiscovery.k8s.io;v=v2;as=APIGroupDiscoveryList, application/json;q=0.9'
_MAX_DOCUMENT_BYTES = 16 * 1024 * 1024
_CHUNK_BYTES = 64 * 1024
_STATE = CapabilityState
_REQUEST_ERRORS = {
    'denied': (_STATE.DENIED, 'DiscoveryDenied'),
    'unauthenticated': (_STATE.DENIED, 'DiscoveryUnauthenticated'),
    'not_found': (_STATE.FAILED, 'DiscoveryEndpointUnavailable'),
    'gone': (_STATE.FAILED, 'DiscoveryEndpointUnavailable'),
    'timed_out': (_STATE.FAILED, 'DiscoveryTimedOut'),
    'tls_failed': (_STATE.FAILED, 'DiscoveryTlsFailed'),
    'throttled': (_STATE.FAILED, 'DiscoveryThrottled'),
}


async def discover(
    session: KubernetesSession, resources: Iterable[ApiResource] | None = None,
) -> Mapping[ApiResource, Capability]:
    """Return stable v1 capabilities per approved resource, with no inference about the caller's RBAC."""
    groups: dict[str, set[str]] = {}
    for key in RESOURCE_SCOPES if resources is None else resources:
        if not isinstance(key, ApiResource) or key not in RESOURCE_SCOPES:
            raise ValueError('Discovery can request only approved Kubernetes API resources.')
        groups.setdefault(key.group, set()).add(key.name)
    found = {}
    for core in (True, False):
        selected = {group: names for group, names in groups.items() if (group == '') == core}
        if selected:
            found.update(await _root(session, selected, core))
    return MappingProxyType(dict(sorted(found.items())))


async def _root(session: KubernetesSession, groups: Mapping[str, set[str]], core: bool) -> dict[ApiResource, Capability]:
    path = '/api' if core else '/apis'
    document = await _fetch(session, path, _ACCEPT)
    if isinstance(document, Capability):
        return _all(groups, document)
    try:
        aggregated, catalog = group_catalog(document, core, groups)
    except InvalidDiscovery:
        return _all(groups, _unavailable(_STATE.FAILED, 'DiscoveryMalformed', path))
    found = {}
    for group, names in sorted(groups.items()):
        found.update(await _group(session, group, names, catalog.get(group), aggregated))
    return found


async def _group(session: KubernetesSession, group: str, names: set[str], entry: dict | None,
                 aggregated: bool) -> dict[ApiResource, Capability]:
    path = '/apis' if group else '/api'
    if entry is None:
        return _all({group: names}, _unavailable(_STATE.ABSENT, 'DiscoveryGroupAbsent', path))
    try:
        offer = group_offer(entry, group, aggregated=aggregated, wanted=names)
    except InvalidDiscovery:
        return _all({group: names}, _unavailable(_STATE.FAILED, 'DiscoveryMalformed', path))
    if not offer.stable:
        return _all({group: names}, _unavailable(_STATE.UNSUPPORTED, 'DiscoveryStableVersionUnavailable', path))
    if offer.resources is not None:
        return _capabilities(group, names, offer.resources, path, aggregated=True)
    return await _unaggregated(session, group, names, version_path(group))


async def _unaggregated(
    session: KubernetesSession, group: str, names: set[str], path: str,
) -> dict[ApiResource, Capability]:
    document = await _fetch(session, path, _JSON)
    if isinstance(document, Capability):
        return _all({group: names}, document)
    try:
        resources = resource_list(document, group, names)
    except InvalidDiscovery:
        return _all({group: names}, _unavailable(_STATE.FAILED, 'DiscoveryMalformed', path))
    return _capabilities(group, names, resources, path, aggregated=False)


def _capabilities(
    group: str, names: set[str], resources: dict[str, dict], path: str, *, aggregated: bool,
) -> dict[ApiResource, Capability]:
    return {key: _capability(key, resources.get(key.name), path, aggregated=aggregated)
            for key in (ApiResource(group, name) for name in names)}


def _capability(key: ApiResource, entry: dict | None, path: str, *, aggregated: bool) -> Capability:
    if entry is None:
        return _unavailable(_STATE.ABSENT, 'DiscoveryResourceAbsent', path)
    try:
        scope, verbs = advertised(entry, aggregated=aggregated)
    except InvalidDiscovery:
        return _unavailable(_STATE.FAILED, 'DiscoveryMalformed', path)
    if scope is not RESOURCE_SCOPES[key]:
        return _unavailable(_STATE.FAILED, 'DiscoveryScopeMismatch', path)
    if 'list' not in verbs:
        return Capability(_STATE.UNSUPPORTED, 'DiscoveryListUnavailable', f'GET {path}', 'v1', scope, verbs)
    return Capability(_STATE.AVAILABLE, 'DiscoveryAdvertised', f'GET {path}', 'v1', scope, verbs)


def _all(groups: Mapping[str, set[str]], value: Capability) -> dict[ApiResource, Capability]:
    return {ApiResource(group, name): value for group, names in groups.items() for name in names}


def _unavailable(state: CapabilityState, reason: str, path: str) -> Capability:
    return Capability(state, reason, f'GET {path}')


async def _fetch(session: KubernetesSession, path: str, accept: str) -> dict | Capability:
    try:
        body = await session.call(partial(_read, path=path, accept=accept))
    except SessionError as error:
        state, reason = _REQUEST_ERRORS.get(error.code, (_STATE.FAILED, 'DiscoveryRequestFailed'))
        return _unavailable(state, reason, path)
    if body is None:
        return _unavailable(_STATE.FAILED, 'DiscoveryDocumentTooLarge', path)
    try:
        document = json.loads(body, object_pairs_hook=_unique_fields, parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        document = None
    if not isinstance(document, dict):
        return _unavailable(_STATE.FAILED, 'DiscoveryMalformed', path)
    return document


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidDiscovery
    return result


def _invalid_constant(_: str) -> None:
    raise InvalidDiscovery


async def _read(client: ApiClient, *, path: str, accept: str) -> bytearray | None:
    wrapped = await client.call_api('GET', client.configuration.host + path, header_params={'Accept': accept})
    response = wrapped.response
    try:
        if response.status != 200:
            raise SessionError('request_failed')
        body = bytearray()
        async for chunk in response.content.iter_chunked(_CHUNK_BYTES):
            if len(body) + len(chunk) > _MAX_DOCUMENT_BYTES:
                return None
            body.extend(chunk)
        return body
    finally:
        response.close()
