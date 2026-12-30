"""Synthetic projected pages through the provider, authenticated session and inventory."""

import asyncio
from collections import defaultdict, deque
from unittest.mock import AsyncMock
from urllib.parse import parse_qs

import pytest

from piarun.model import GapStatus, Inventory, Place, ResourceRef
from piarun.providers.contract import Selection
from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, RESOURCE_SCOPES, Scope
from piarun.providers.kubernetes.projection import ProjectedPage
from piarun.providers.kubernetes.provider import KubernetesProvider
from piarun.providers.kubernetes.rbac import require_read
from piarun.providers.kubernetes.resource_fields import RESOURCE_FIELDS
from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_discovery import AUTH, TARGET, SyntheticSdk, aggregate, group, resource


NAMESPACES = '/api/v1/namespaces'
PODS_A = f'{NAMESPACES}/team-a/pods'
PODS_B = f'{NAMESPACES}/team-b/pods'
NODES = '/api/v1/nodes'


def item(name, uid, namespace=None, **fields):
    metadata = {'name': name, 'uid': uid}
    if namespace is not None:
        metadata['namespace'] = namespace
    return {'metadata': metadata, **fields}


def page(*items, version='35', continuation=None, complete=True, label_coverage=None):
    return ProjectedPage(items, version, continuation, complete, label_coverage)


class Reader:
    account_id = TARGET.account_id
    origin = TARGET.origin

    def __init__(self, replies):
        self.replies = {path: deque(results) for path, results in replies.items()}
        self.calls = []

    async def read_page(self, request):
        require_read('GET', request.path, request.query)
        self.calls.append(request)
        if request.path not in self.replies:
            return page()
        result = self.replies[request.path].popleft()
        if isinstance(result, Exception):
            raise result
        return result


def sdk_for(monkeypatch, *, overrides=None):
    groups = defaultdict(list)
    for (api_group, name), scope in RESOURCE_SCOPES.items():
        groups[api_group].append(resource(name, scope.value, ('list',)))
    responses = {
        '/api': aggregate(group('', *groups.pop(''))),
        '/apis': aggregate(*(group(name, *entries) for name, entries in groups.items())),
        '/version': {'gitVersion': 'v1.37.4-eks.example'},
    }
    responses.update(overrides or {})
    sdk = SyntheticSdk(responses)
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', lambda *_: sdk)
    return sdk


def collect(monkeypatch, reader, services, *, namespaces=None, overrides=None):
    sdk = sdk_for(monkeypatch, overrides=overrides)

    async def run():
        async with open_session(TARGET, AUTH, parallel=4) as session:
            provider = KubernetesProvider(session, reader=reader, namespaces=namespaces)
            return Inventory.of([part async for part in provider.collect(Selection(frozenset(services)), 3)])

    result = asyncio.run(run())
    sdk.close.assert_awaited_once()
    for reply in sdk.wire:
        reply.close.assert_called_once()
    return result, [path for method, path, _ in sdk.calls if method == 'GET']


def test_paginated_full_scope_preserves_distinct_stable_ids_and_versions(monkeypatch):
    token = 'opaque+/=&'
    reader = Reader({
        NAMESPACES: [page(item('team-b', 'ns-b'), continuation='next'), page(item('team-a', 'ns-a'))],
        PODS_A: [page(item('name.with.dots', 'uid-1', 'team-a'), continuation=token),
                 page(item('later', 'uid-2', 'team-a'))],
        PODS_B: [page(item('name.with.dots', 'uid-3', 'team-b', spec={'hostPID': False}))],
        NODES: [page(item('worker', 'node-1', status={'nodeInfo': {'kubeletVersion': 'v1.37.3'}}))],
    })
    result, paths = collect(monkeypatch, reader, {'workloads', 'cluster', 'admission'})
    assert set(paths) == {'/version', '/api', '/apis'}
    assert result.is_complete and len(result.resources) == 6
    cluster = Place('kubernetes', TARGET.account_id, 'cluster', 'global')
    assert result.look_up(cluster, 'serverVersion').value == 'v1.37.4-eks.example'
    assert result.look_up(cluster, 'verifiedLists', 'nodes').value is True
    pods = [part for part in result.resources if part.ref.kind == 'core/pods']
    assert [pod.ref for pod in pods] == [
        ResourceRef(Place('kubernetes', TARGET.account_id, 'workloads', 'global'), 'core/pods', name,
                    ('namespaces', namespace))
        for namespace, name in [('team-a', 'later'), ('team-a', 'name.with.dots'), ('team-b', 'name.with.dots')]
    ]
    assert [pod.properties['uid'] for pod in pods] == ['uid-2', 'uid-1', 'uid-3']
    assert [pod.properties['apiVersion'] for pod in pods] == ['v1'] * 3
    assert pods[-1].properties['spec']['hostPID'] is False
    assert sum(request.path == NAMESPACES for request in reader.calls) == 2
    assert [parse_qs(request.query) for request in reader.calls if request.path == PODS_A] == [
        {'limit': ['250']}, {'limit': ['250'], 'continue': [token]},
    ]


def test_retry_limit_and_denial_leave_other_namespaces_intact(monkeypatch):
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.sleep', AsyncMock())
    reader = Reader({
        PODS_A: [SessionError('throttled'), SessionError('throttled'), page(item('pod', 'a', 'team-a'))],
        PODS_B: [SessionError('denied')],
    })
    result, _ = collect(monkeypatch, reader, {'workloads'}, namespaces=('team-b', 'team-a', 'team-a'))
    assert tuple(part.properties['uid'] for part in result.resources) == ('a',)
    assert (GapStatus.DENIED, 'ListDenied', PODS_B) in {(g.status, g.reason, g.operation) for g in result.gaps}
    assert {g.reason for g in result.gaps} == {'NamespaceScopeLimited', 'ListDenied'}
    assert [r.path for r in reader.calls].count(PODS_A) == 3
    assert [r.path for r in reader.calls].count(PODS_B) == 1
    assert not any(r.path == NAMESPACES or r.namespace is None for r in reader.calls)


@pytest.mark.parametrize(('bad_page', 'reason'), [
    (SessionError('gone'), 'SnapshotExpired'),
    (SessionError('throttled'), 'ListThrottled'),
    (page(item('new', 'new', 'team-a'), version='changed'), 'InvalidListPage'),
    (page(continuation='next'), 'RepeatedContinuation'),
    (page(item('present', 'other', 'team-a'), {'metadata': None}), 'InvalidProjectedItem'),
    (page(complete=False), 'IncompleteProjection'),
])
def test_mid_list_failures_retain_prior_and_unrelated_evidence(monkeypatch, bad_page, reason):
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.sleep', AsyncMock())
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'), item('team-b', 'ns-b'))],
        PODS_A: [page(item('present', 'first', 'team-a'), continuation='next'), bad_page, bad_page, bad_page],
        PODS_B: [page(item('other', 'sibling', 'team-b'))],
    })
    result, _ = collect(monkeypatch, reader, {'workloads'})
    assert [part.properties['uid'] for part in result.resources] == ['first', 'sibling']
    assert [(gap.status, gap.reason, gap.operation) for gap in result.gaps] == [(GapStatus.PARTIAL, reason, PODS_A)]


def test_partial_namespace_inventory_propagates_gap_with_observed_names(monkeypatch):
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'), item('../outside', 'ns-b'))],
        PODS_A: [page(item('pod', 'a', 'team-a'))],
    })
    result, _ = collect(monkeypatch, reader, {'workloads'})
    assert [part.ref.id for part in result.resources] == ['pod']
    assert [gap.reason for gap in result.gaps] == ['NamespaceInventoryIncomplete']
    assert all(r.namespace == 'team-a' for r in reader.calls if r.path != NAMESPACES)


def test_every_approved_resource_has_a_unique_projection_service(monkeypatch):
    reader = Reader({NAMESPACES: [page(item('team-a', 'ns-a'))]})
    result, _ = collect(monkeypatch, reader, KubernetesProvider.permissions)
    keys = [r.resource for r in reader.calls]
    assert set(keys) == set(RESOURCE_SCOPES) == set(RESOURCE_FIELDS) and len(keys) == 21
    assert all((r.namespace is not None) == (RESOURCE_SCOPES[r.resource] is Scope.NAMESPACED) for r in reader.calls)
    assert result.is_complete and [r.ref.id for r in result.resources] == ['team-a']
    assert ApiResource('', 'secrets') not in keys
