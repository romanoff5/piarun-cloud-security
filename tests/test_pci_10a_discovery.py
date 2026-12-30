"""Synthetic Kubernetes discovery formats and stable capability negotiation."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from piarun.model import GLOBAL, GapStatus, Inventory, Place
from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, CapabilityState, Scope
from piarun.providers.kubernetes.discovery import discover
from piarun.providers.kubernetes.session import open_session


ORIGIN = 'https://discovery.invalid'
TARGET = ClusterTarget('cluster-id', 'chosen-context', ORIGIN)
AUTH = Credentials('-----BEGIN CERTIFICATE-----\nsynthetic', token='synthetic-key')
PODS = ApiResource('', 'pods')
NODES = ApiResource('', 'nodes')
SERVICES = ApiResource('', 'services')
DEPLOYMENTS = ApiResource('apps', 'deployments')
INGRESSES = ApiResource('networking.k8s.io', 'ingresses')
NETWORK = ApiResource('networking.k8s.io', 'networkpolicies')
POLICIES = ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicies')


class Wire:
    def __init__(self, value, status=200):
        self.status = status
        self.payload = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.content = self
        self.close = Mock()

    async def iter_chunked(self, size):
        for offset in range(0, len(self.payload), size):
            yield self.payload[offset:offset + size]


class SyntheticSdk:
    def __init__(self, responses):
        self.configuration = SimpleNamespace(host=ORIGIN)
        self.responses = responses
        self.calls = []
        self.wire = []
        self.close = AsyncMock()

    async def call_api(self, method, url, *, header_params):
        path = url.removeprefix(ORIGIN)
        self.calls.append((method, path, header_params['Accept']))
        value = self.responses[path]
        if isinstance(value, Exception):
            raise value
        reply = value if isinstance(value, Wire) else Wire(value)
        self.wire.append(reply)
        return SimpleNamespace(response=reply)


def perform(monkeypatch, replies, keys):
    sdk = SyntheticSdk(replies)
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', Mock(return_value=sdk))

    async def run():
        async with open_session(TARGET, AUTH) as session:
            return await discover(session, keys)

    result = asyncio.run(run())
    sdk.close.assert_awaited_once()
    for reply in sdk.wire:
        reply.close.assert_called_once()
    return result, sdk.calls


def group(name, *resources, version='v1', freshness='Current'):
    metadata = {'name': name} if name else {}
    return {'metadata': metadata, 'versions': [{'version': version, 'freshness': freshness, 'resources': list(resources)}]}


def aggregate(*groups):
    return {'apiVersion': 'apidiscovery.k8s.io/v2', 'kind': 'APIGroupDiscoveryList', 'items': list(groups)}


def resource(name, scope='Namespaced', verbs=('list', 'get')):
    return {'resource': name, 'scope': scope, 'verbs': list(verbs)}


def root_groups(*names):
    return {'apiVersion': 'v1', 'kind': 'APIGroupList', 'groups': [
        {'name': name, 'versions': [{'version': 'v1', 'groupVersion': f'{name}/v1'}]} for name in names
    ]}


def legacy_list(group_version, *entries):
    return {'apiVersion': 'v1', 'kind': 'APIResourceList', 'groupVersion': group_version, 'resources': [
        {'name': name, 'namespaced': namespaced, 'verbs': ['list', 'get']} for name, namespaced in entries
    ]}


def paths(calls):
    assert all(method == 'GET' for method, _, _ in calls)
    return [path for _, path, _ in calls]


def test_aggregated_discovery_uses_only_two_roots_and_preserves_scope(monkeypatch):
    result, calls = perform(monkeypatch, {
        '/api': aggregate(group('', resource('pods'), resource('nodes', 'Cluster'), resource('secrets'))),
        '/apis': aggregate(group('apps', resource('deployments', verbs=('list', 'watch', 'update')))),
    }, [PODS, NODES, DEPLOYMENTS, PODS])
    assert paths(calls) == ['/api', '/apis']
    assert all('g=apidiscovery.k8s.io;v=v2;as=APIGroupDiscoveryList' in accept for _, _, accept in calls)
    assert set(result) == {PODS, NODES, DEPLOYMENTS}
    assert result[NODES].scope is Scope.CLUSTER and result[PODS].scope is Scope.NAMESPACED
    assert result[DEPLOYMENTS].state is CapabilityState.AVAILABLE
    assert result[DEPLOYMENTS].version == 'v1' and result[DEPLOYMENTS].verbs == {'list', 'watch', 'update'}


def test_legacy_fallback_follows_stable_versions_only(monkeypatch):
    roots = root_groups('apps', 'networking.k8s.io')
    roots['groups'][1]['versions'] = [{'groupVersion': 'networking.k8s.io/v1beta1', 'version': 'v1beta1'}]
    roots['groups'].append({'name': 'extensions', 'versions': [{'groupVersion': 'extensions/v1beta1', 'version': 'v1beta1'}]})
    result, calls = perform(monkeypatch, {
        '/api': {'kind': 'APIVersions', 'versions': ['v1'], 'serverAddressByClientCIDRs': [{'serverAddress': 'ignored'}]},
        '/api/v1': legacy_list('v1', ('pods', True), ('pods/log', True)),
        '/apis': roots,
        '/apis/apps/v1': legacy_list('apps/v1', ('deployments', True)),
    }, [PODS, DEPLOYMENTS, INGRESSES])
    assert paths(calls) == ['/api', '/api/v1', '/apis', '/apis/apps/v1']
    assert calls[1][2] == calls[3][2] == 'application/json'
    assert result[PODS].scope is Scope.NAMESPACED and result[DEPLOYMENTS].state is CapabilityState.AVAILABLE
    unsupported = result[INGRESSES]
    assert unsupported.state is CapabilityState.UNSUPPORTED and unsupported.version is None
    assert unsupported.gap(Place('kubernetes', 'cluster-id', 'network', GLOBAL), optional=True).status is GapStatus.UNSUPPORTED


def test_only_confirmed_optional_absence_can_omit_a_gap(monkeypatch):
    result, calls = perform(monkeypatch, {'/apis': aggregate(group('networking.k8s.io', resource('networkpolicies')))},
                            [INGRESSES, NETWORK, POLICIES])
    assert paths(calls) == ['/apis']
    where = Place('kubernetes', 'cluster-id', 'network', GLOBAL)
    assert result[INGRESSES].reason == 'DiscoveryResourceAbsent' and result[POLICIES].reason == 'DiscoveryGroupAbsent'
    for key in (INGRESSES, POLICIES):
        record = result[key]
        assert record.state is CapabilityState.ABSENT and record.gap(where, optional=True) is None
        gap = record.gap(where)
        assert gap.status is GapStatus.UNSUPPORTED and gap.operation == 'GET /apis'
        assert not Inventory.of([gap]).is_complete


def test_stale_and_fresh_groups_are_handled_independently(monkeypatch):
    result, calls = perform(monkeypatch, {
        '/apis': aggregate(group('apps', freshness='Stale'), group('networking.k8s.io', resource('ingresses'))),
        '/apis/apps/v1': legacy_list('apps/v1', ('deployments', True)),
    }, [INGRESSES, DEPLOYMENTS])
    assert paths(calls) == ['/apis', '/apis/apps/v1']
    assert result[DEPLOYMENTS].state is CapabilityState.AVAILABLE and result[DEPLOYMENTS].operation == 'GET /apis/apps/v1'
    assert result[INGRESSES].state is CapabilityState.AVAILABLE and result[INGRESSES].operation == 'GET /apis'


@pytest.mark.parametrize(('code', 'state', 'reason'), [
    ('denied', CapabilityState.DENIED, 'DiscoveryDenied'),
    ('unauthenticated', CapabilityState.DENIED, 'DiscoveryUnauthenticated'),
    ('not_found', CapabilityState.FAILED, 'DiscoveryEndpointUnavailable'),
    ('throttled', CapabilityState.FAILED, 'DiscoveryThrottled'),
    ('timed_out', CapabilityState.FAILED, 'DiscoveryTimedOut'),
])
def test_unreadable_stale_fallback_is_never_absence(monkeypatch, code, state, reason):
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.sleep', AsyncMock())
    result, calls = perform(monkeypatch, {
        '/apis': aggregate(group('apps', resource('deployments'), freshness='Stale')),
        '/apis/apps/v1': SessionError(code),
    }, [DEPLOYMENTS])
    attempts = 3 if code in ('throttled', 'timed_out') else 1
    assert paths(calls) == ['/apis', *(['/apis/apps/v1'] * attempts)]
    record = result[DEPLOYMENTS]
    assert record.state is state and record.reason == reason and not record.verbs
    assert record.gap(Place('kubernetes', 'cluster-id', 'workloads', GLOBAL), optional=True) is not None
