"""Read-only Kubernetes collection using the existing authenticated session and inventory contract."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from contextlib import aclosing
from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING

from piarun.model import GLOBAL, Gap, GapStatus, Place, Resource, Setting
from piarun.providers.kubernetes.capabilities import ApiResource, Capability, RESOURCE_SCOPES, Scope
from piarun.providers.kubernetes.cluster_version import PATH, server_version
from piarun.providers.kubernetes.collection_stream import Stream, concurrent
from piarun.providers.kubernetes.discovery import discover
from piarun.providers.kubernetes.pages import collect_pages
from piarun.providers.kubernetes.projection import ListRequest, ProjectedListReader
from piarun.providers.kubernetes.rbac import collection_path, version_path
from piarun.providers.kubernetes.resource_fields import RESOURCE_FIELDS

if TYPE_CHECKING:
    from piarun.providers.contract import Selection
    from piarun.providers.kubernetes.session import KubernetesSession


_NAMESPACES = ApiResource('', 'namespaces')
_NETWORK_POLICIES = ApiResource('networking.k8s.io', 'networkpolicies')
_POD_CONTROLLERS = frozenset({
    ApiResource('apps', 'daemonsets'), ApiResource('apps', 'statefulsets'), ApiResource('batch', 'jobs'),
})
_VERIFIED_LISTS = frozenset({ApiResource('', 'nodes'),
                            ApiResource('storage.k8s.io', 'storageclasses'),
                            ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicies'),
                            ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicybindings')})
_NAMESPACED = Scope.NAMESPACED
_SERVICES = frozenset(service for service, _ in RESOURCE_FIELDS.values())
_SCOPE_OPERATION = 'NamespaceScope'


def _service_permissions(service: str) -> frozenset[str]:
    keys = [key for key, (owner, _) in RESOURCE_FIELDS.items() if owner == service]
    if any(RESOURCE_SCOPES[key] is _NAMESPACED for key in keys):
        keys.append(_NAMESPACES)  # P11 is also required for full namespace scope.
    grants = {f'list {key.group or "core"}/{key.name}' for key in keys}
    for key in keys:
        grants.update((f'get {version_path(key.group)}', f'get {"/apis" if key.group else "/api"}'))
    if service == 'cluster':
        grants.add(f'get {PATH}')
    return frozenset(grants)


class KubernetesProvider:
    """Collect scoped evidence. The caller owns the session and authorizes any reader at construction."""

    permissions = MappingProxyType({service: _service_permissions(service) for service in sorted(_SERVICES)})

    def __init__(self, session: KubernetesSession, *, reader: ProjectedListReader | None = None,
                 namespaces: Iterable[str] | None = None):
        """None enumerates the full namespace scope via P11. A supplied iterable limits the scope."""
        if reader is not None and (reader.account_id, reader.origin) != (session.account.account, session.origin):
            raise ValueError('The projected reader does not match the selected cluster.')
        if isinstance(namespaces, (str, bytes)):
            raise ValueError('Supply namespace names as an iterable of names.')
        self._session = session
        self._reader = reader
        self._namespaces = None if namespaces is None else _checked_namespaces(namespaces)

    async def collect(self, selection: Selection, parallel: int) -> Stream:
        """Yield resources, a server setting and explicit gaps through Piarun's provider contract."""
        if type(parallel) is not int or parallel < 1:
            raise ValueError('Collection parallelism must be a positive integer.')
        services = selection.services & _SERVICES
        for service in sorted(selection.services - services):
            yield Gap(self._place(service), GapStatus.UNSUPPORTED, 'UnknownService')
        if 'cluster' in services:
            yield await server_version(self._session, self._place('cluster'))
        if self._reader is None:
            for service in sorted(services):
                yield Gap(self._place(service), GapStatus.UNSUPPORTED, 'ProjectionUnavailable')
            return
        async with aclosing(self._resources(services, parallel)) as stream:
            async for observation in stream:
                yield observation

    async def _resources(self, services: frozenset[str], parallel: int) -> Stream:
        keys = tuple(key for key, (service, _) in RESOURCE_FIELDS.items() if service in services)
        scoped = frozenset(RESOURCE_FIELDS[key][0] for key in keys if RESOURCE_SCOPES[key] is _NAMESPACED)
        if scoped and self._namespaces is None:
            async with aclosing(self._full_scope(keys, scoped, parallel)) as stream:
                async for record in stream:
                    yield record
            return
        for service in sorted(scoped):
            yield Gap(self._place(service), GapStatus.PARTIAL, 'NamespaceScopeLimited', _SCOPE_OPERATION)
        capabilities = await discover(self._session, keys)
        streams = self._streams(keys, capabilities, self._namespaces or ())
        async with aclosing(concurrent(streams, parallel)) as results:
            async for record in results:
                yield record

    async def _full_scope(self, keys: tuple[ApiResource, ...], scoped: frozenset[str], parallel: int) -> Stream:
        capabilities = await discover(self._session, (*keys, _NAMESPACES))
        names = []
        incomplete = False
        async with aclosing(self._read(capabilities[_NAMESPACES], _NAMESPACES, None)) as stream:
            async for record in stream:
                if isinstance(record, Resource):
                    names.append(record.ref.id)
                else:
                    incomplete = True
                if _NAMESPACES in keys:
                    yield record
        if incomplete:
            for service in sorted(scoped):
                yield Gap(self._place(service), GapStatus.PARTIAL, 'NamespaceInventoryIncomplete', _SCOPE_OPERATION)
        remaining = tuple(key for key in keys if key != _NAMESPACES)
        streams = self._streams(remaining, capabilities, tuple(sorted(names)))
        async with aclosing(concurrent(streams, parallel)) as results:
            async for record in results:
                yield record

    def _streams(self, keys: tuple[ApiResource, ...], capabilities: Mapping[ApiResource, Capability],
                 namespaces: tuple[str, ...]) -> Iterator[Stream]:
        for key in keys:
            scopes = namespaces if RESOURCE_SCOPES[key] is _NAMESPACED else (None,)
            for namespace in scopes:
                yield self._read(capabilities[key], key, namespace)

    async def _read(self, capability: Capability, key: ApiResource, namespace: str | None) -> Stream:
        place = self._place(RESOURCE_FIELDS[key][0])
        request = ListRequest(key, namespace)
        gap = capability.gap(place)
        if gap is not None:
            yield replace(gap, operation=request.path)
            return
        assert self._reader is not None
        complete = True
        async with aclosing(collect_pages(self._session, self._reader, place, request)) as stream:
            async for record in stream:
                if isinstance(record, Gap):
                    complete = False
                yield record
        if complete and key == _NETWORK_POLICIES and namespace is not None:
            # Only a completed list establishes that no policy selected an observed Pod.
            yield Setting(place, ('networkPolicyLists', namespace), True)
        if complete and key in _VERIFIED_LISTS:
            yield Setting(place, ('verifiedLists', key.name), True)
        if complete and key in _POD_CONTROLLERS and namespace is not None:
            yield Setting(place, ('workloadControllerLists', namespace, key.name), True)

    def _place(self, service: str) -> Place:
        return replace(self._session.account, service=service, region=GLOBAL)


def _checked_namespaces(namespaces: Iterable[str]) -> tuple[str, ...]:
    names = set()
    for namespace in namespaces:
        collection_path(ApiResource('', 'pods'), namespace)
        names.add(namespace)
    return tuple(sorted(names))
