"""Discovery failure, cancellation and authorization boundaries, with no cluster traffic."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from kubernetes.aio.client.rest import RESTClientObject
import pytest

from piarun.model import GLOBAL, GapStatus, Inventory, Place
from piarun.providers.kubernetes.auth import Credentials, SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, CapabilityState
from piarun.providers.kubernetes.discovery import discover
from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_auth_transport import pair
from tests.test_pci_10a_discovery import (
    AUTH, DEPLOYMENTS, NODES, PODS, SERVICES, TARGET, SyntheticSdk, Wire,
    aggregate, group, legacy_list, paths, perform, resource, root_groups,
)


def location(service='pods'):
    return Place('kubernetes', TARGET.account_id, service, GLOBAL)


def test_denied_root_does_not_hide_other_discovery_evidence(monkeypatch):
    result, calls = perform(monkeypatch, {
        '/api': SessionError('denied'),
        '/apis': aggregate(group('apps', resource('deployments'))),
    }, [PODS, DEPLOYMENTS])
    assert paths(calls) == ['/api', '/apis']
    assert result[PODS].state is CapabilityState.DENIED
    denied = result[PODS].gap(location(), optional=True)
    assert denied.status is GapStatus.DENIED and not Inventory.of([denied]).is_complete
    assert result[DEPLOYMENTS].state is CapabilityState.AVAILABLE


def test_scope_and_verb_mismatches_are_not_assessable(monkeypatch):
    result, calls = perform(monkeypatch, {'/api': aggregate(group('',
        resource('pods', verbs=('get', 'watch')), resource('nodes'), resource('services'),
    ))}, [PODS, NODES, SERVICES])
    assert paths(calls) == ['/api']
    assert result[PODS].state is CapabilityState.UNSUPPORTED and result[PODS].reason == 'DiscoveryListUnavailable'
    assert result[NODES].state is CapabilityState.FAILED and result[NODES].reason == 'DiscoveryScopeMismatch'
    assert result[SERVICES].state is CapabilityState.AVAILABLE
    assert all(result[key].gap(location(), optional=True) is not None for key in (PODS, NODES))


@pytest.mark.parametrize('bad', [
    b'{"kind": "APIVersions"',
    b'{"kind":"APIVersions","versions":[],"versions":["v1"]}',
    b'{"kind":"APIVersions","versions":["v1"],"ignored":NaN}',
    {'apiVersion': 'apidiscovery.k8s.io/v2beta1', 'kind': 'APIGroupDiscoveryList', 'items': []},
    {'kind': 'APIVersions', 'versions': None},
])
def test_malformed_root_is_a_gap_without_paths_derived_from_data(monkeypatch, bad):
    result, calls = perform(monkeypatch, {'/api': bad}, [PODS])
    assert paths(calls) == ['/api']
    assert result[PODS].reason == 'DiscoveryMalformed'
    assert result[PODS].gap(location(), optional=True).status is GapStatus.FAILED


def test_wrong_group_version_on_fallback_cannot_establish_absence(monkeypatch):
    result, calls = perform(monkeypatch, {
        '/apis': root_groups('apps'), '/apis/apps/v1': legacy_list('apps/v1beta1', ('deployments', True)),
    }, [DEPLOYMENTS])
    assert paths(calls) == ['/apis', '/apis/apps/v1']
    assert result[DEPLOYMENTS].reason == 'DiscoveryMalformed'
    assert result[DEPLOYMENTS].state is CapabilityState.FAILED


def test_current_aggregate_omitting_resources_uses_exact_fallback(monkeypatch):
    offered = group('apps', resource('deployments'))
    offered['versions'][0].pop('resources')
    result, calls = perform(monkeypatch, {
        '/apis': aggregate(offered), '/apis/apps/v1': legacy_list('apps/v1', ('deployments', True)),
    }, [DEPLOYMENTS])
    assert paths(calls) == ['/apis', '/apis/apps/v1']
    assert result[DEPLOYMENTS].state is CapabilityState.AVAILABLE


def test_current_aggregate_explicit_empty_resources_remain_absent(monkeypatch):
    result, calls = perform(monkeypatch, {'/apis': aggregate(group('apps'))}, [DEPLOYMENTS])
    assert paths(calls) == ['/apis']
    assert result[DEPLOYMENTS].state is CapabilityState.ABSENT


def test_aggregate_omitting_served_versions_cannot_establish_absence(monkeypatch):
    offered = group('apps')
    offered.pop('versions')
    result, calls = perform(monkeypatch, {'/apis': aggregate(offered)}, [DEPLOYMENTS])
    assert paths(calls) == ['/apis']
    assert result[DEPLOYMENTS].state is CapabilityState.FAILED


def test_malformed_resource_does_not_discard_healthy_sibling(monkeypatch):
    result, calls = perform(monkeypatch, {'/api': aggregate(group('',
        resource('pods', verbs=('list', 7)), resource('services'),
    ))}, [PODS, SERVICES])
    assert paths(calls) == ['/api']
    assert result[PODS].reason == 'DiscoveryMalformed'
    assert result[SERVICES].state is CapabilityState.AVAILABLE


def test_oversized_discovery_is_explicitly_failed_not_truncated(monkeypatch):
    data = b' ' * (16 * 1024 * 1024 + 1)
    result, calls = perform(monkeypatch, {'/api': data}, [PODS])
    assert paths(calls) == ['/api']
    record = result[PODS]
    assert record.reason == 'DiscoveryDocumentTooLarge' and record.state is CapabilityState.FAILED
    assert record.gap(location(), optional=True).status is GapStatus.FAILED


def test_http_partial_content_cannot_establish_absence(monkeypatch):
    partial_listing = Wire(aggregate(group('')), status=206)
    result, calls = perform(monkeypatch, {'/api': partial_listing}, [PODS])
    assert paths(calls) == ['/api']
    assert result[PODS].gap(location(), optional=True).status is GapStatus.FAILED


@pytest.mark.parametrize('key', [ApiResource('', 'secrets'), ApiResource('', 'pods/log'), ApiResource('custom.io', 'widgets')])
def test_unapproved_selection_cannot_start_discovery(monkeypatch, key):
    sdk = SyntheticSdk({})
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', Mock(return_value=sdk))

    async def run():
        async with open_session(TARGET, AUTH) as session:
            assert not await discover(session, [])
            with pytest.raises(ValueError, match='only approved'):
                await discover(session, [PODS, key])

    asyncio.run(run())
    assert not sdk.calls
    sdk.close.assert_awaited_once()


def test_cancellation_releases_the_response_and_closes_the_client(monkeypatch):
    async def run():
        started = asyncio.Event()
        closed = Mock()
        client_close = AsyncMock()

        async def chunks(_):
            started.set()
            await asyncio.Future()
            yield b''

        wire = SimpleNamespace(status=200, content=SimpleNamespace(iter_chunked=chunks), close=closed)
        sdk = SimpleNamespace(configuration=SimpleNamespace(host=TARGET.origin), close=client_close,
                              call_api=AsyncMock(return_value=SimpleNamespace(response=wire)))
        monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', Mock(return_value=sdk))

        async def scan():
            async with open_session(TARGET, AUTH) as session:
                await discover(session, [PODS])

        task = asyncio.create_task(scan())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        closed.assert_called_once()
        client_close.assert_awaited_once()

    asyncio.run(run())


def test_pinned_sdk_uses_the_authenticated_session_for_each_discovery_request(pair, monkeypatch):
    wire = Wire(aggregate(group('', resource('pods'))))
    request = AsyncMock(return_value=SimpleNamespace(response=wire))
    monkeypatch.setattr(RESTClientObject, 'request', request)

    async def run():
        credentials = Credentials(pair[0].decode('ascii'), token='synthetic-key')
        async with open_session(TARGET, credentials) as session:
            assert (await discover(session, [PODS]))[PODS].state is CapabilityState.AVAILABLE

    asyncio.run(run())
    method, url = request.call_args.args
    assert (method, url) == ('GET', TARGET.origin + '/api')
    request.assert_awaited_once()
    wire.close.assert_called_once()
