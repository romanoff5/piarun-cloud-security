"""Synthetic authorization boundaries for the authenticated Kubernetes client."""

import asyncio
import ssl
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import aiohttp
from multidict import CIMultiDict
import pytest
from yarl import URL

from piarun.model import GLOBAL, GapStatus, Inventory, Place
from piarun.providers.kubernetes import transport
from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, CapabilityState
from piarun.providers.kubernetes.discovery import discover
from piarun.providers.kubernetes.rbac import collection_path, require_read
from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_auth_transport import pair


TARGET = ClusterTarget('rbac-account', 'chosen-context', 'https://rbac.invalid')
PODS = '/api/v1/namespaces/synthetic/pods'


@pytest.mark.parametrize('method', ['POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'])
def test_non_get_methods_are_rejected(method):
    with pytest.raises(SessionError, match='read-only scope'):
        require_read(method, PODS)


@pytest.mark.parametrize('path', [
    '/api/v1/secrets',
    '/api/v1/namespaces/synthetic/secrets',
    '/api/v1/namespaces/synthetic/secrets/synthetic',
    '/api/v1/namespaces/synthetic/serviceaccounts/synthetic/token',
    '/api/v1/pods',
    '/apis/apps/v1/deployments',
    '/api/v1/namespaces/synthetic/nodes',
    '/api/v1/nodes/synthetic/proxy',
    PODS + '/synthetic',
    PODS + '/synthetic/log',
    PODS + '/synthetic/exec',
    PODS + '/synthetic/attach',
    PODS + '/synthetic/portforward',
    PODS + '/synthetic/ephemeralcontainers',
    PODS + '/*',
    PODS + '/',
    '/api/v1/namespaces//pods',
    '/api/v1/namespaces/synthetic%2Fother/pods',
    '/api/v1/namespaces/synthetic%252Fother/pods',
    '/apis/authentication.k8s.io/v1/tokenreviews',
    '/apis/authorization.k8s.io/v1/subjectaccessreviews',
    '/apis/widgets.example/v1',
    '/apis/networking.k8s.io/v1beta1',
    '/openapi/v3',
    '/api/*',
])
def test_unapproved_get_paths_are_rejected(path):
    with pytest.raises(SessionError, match='read-only scope'):
        require_read('GET', path)


@pytest.mark.parametrize('query', [
    'watch=true', 'watch=1', 'limit=2&watch=true', '%77atch=true', 'limit=2&limit=3',
    'continue=a;watch=true', 'limit=0', 'continue=', 'limit=4&', 'fieldSelector=metadata.name%3Dx', 'continue=a\nb',
])
def test_only_list_pagination_parameters_are_accepted(query):
    with pytest.raises(SessionError, match='read-only scope'):
        require_read('GET', PODS, query)


@pytest.mark.parametrize('header', ['Impersonate-User', 'iMpErSoNaTe-Extra-id', 'X-HTTP-Method-Override',
                                    'X-Rewrite-URL', 'X-Remote-User', 'X-Forwarded-Host', 'Upgrade'])
def test_credential_and_route_overrides_are_rejected(header):
    with pytest.raises(SessionError, match='read-only scope'):
        require_read('GET', PODS, headers=(header,))


def test_get_body_and_queries_on_non_resource_urls_are_rejected():
    with pytest.raises(SessionError, match='read-only scope'):
        require_read('GET', PODS, has_body=True)
    with pytest.raises(SessionError, match='read-only scope'):
        require_read('GET', '/version', 'limit=3')


@pytest.mark.parametrize(('resource', 'namespace'), [
    (ApiResource('', 'pods'), None), (ApiResource('', 'pods'), '../other'), (ApiResource('', 'pods'), 'Uppercase'),
    (ApiResource('', 'nodes'), 'synthetic'), (ApiResource('', 'secrets'), 'synthetic'),
])
def test_collection_path_cannot_expand_scope(resource, namespace):
    with pytest.raises(SessionError, match='read-only scope'):
        collection_path(resource, namespace)


@pytest.mark.parametrize(('path', 'headers'), [
    ('/api/v1/namespaces/synthetic/secrets', {}),
    ('/api/v1/namespaces/synthetic/secrets/synthetic', {}),
    ('/api/v1/namespaces/synthetic/secrets', {'Accept': 'application/json;as=PartialObjectMetadataList;g=meta.k8s.io;v=v1'}),
    (PODS + '?watch=true', {}),
    (PODS, {'X-HTTP-Method-Override': 'DELETE'}),
    (PODS, {'Impersonate-User': 'synthetic-other'}),
])
def test_real_sdk_rejects_forbidden_reads_before_connector(pair, monkeypatch, path, headers):
    connector = AsyncMock(side_effect=AssertionError('forbidden operation reached connector'))
    monkeypatch.setattr(aiohttp.TCPConnector, 'connect', connector)

    async def request(client):
        return await client.call_api('GET', TARGET.origin + path, header_params=headers.copy())

    async def run():
        credentials = Credentials(pair[0].decode('ascii'), token='synthetic-key')
        async with open_session(TARGET, credentials) as session:
            with pytest.raises(SessionError) as caught:
                await session.call(request)
            assert caught.value.code == 'operation_not_allowed'

    asyncio.run(run())
    connector.assert_not_awaited()


def test_real_sdk_does_not_fetch_raw_scoped_list_even_when_rbac_allows_it(pair, monkeypatch):
    connector = AsyncMock(side_effect=AssertionError('raw Kubernetes list reached connector'))
    monkeypatch.setattr(aiohttp.TCPConnector, 'connect', connector)

    async def request(client):
        return await client.call_api('GET', TARGET.origin + PODS + '?limit=100&continue=next%3Dpage')

    async def run():
        credentials = Credentials(pair[0].decode('ascii'), token='synthetic-key')
        async with open_session(TARGET, credentials) as session:
            with pytest.raises(SessionError) as caught:
                await session.call(request)
            assert caught.value.code == 'operation_not_allowed'

    require_read('GET', PODS, 'limit=100&continue=next%3Dpage')
    asyncio.run(run())
    connector.assert_not_awaited()


def test_real_sdk_accepts_metadata_with_canonical_host(pair, monkeypatch):
    async def handshake(request, **_):
        raise aiohttp.ClientConnectorSSLError(request.connection_key, ssl.SSLError('synthetic handshake'))

    connector = AsyncMock(side_effect=handshake)
    monkeypatch.setattr(aiohttp.TCPConnector, 'connect', connector)

    async def request(client):
        return await client.call_api('GET', TARGET.origin + '/version')

    async def run():
        credentials = Credentials(pair[0].decode('ascii'), token='synthetic-key')
        async with open_session(TARGET, credentials) as session:
            with pytest.raises(SessionError) as caught:
                await session.call(request)
            assert caught.value.code == 'tls_failed'

    asyncio.run(run())
    connector.assert_awaited_once()


def test_host_override_is_rejected_before_credentials_are_added():
    request = SimpleNamespace(method='GET', url=URL(TARGET.origin + PODS),
                              headers=CIMultiDict({'Host': 'other.invalid'}), body=b'')
    handler = AsyncMock()
    middleware = transport._bound_read(URL(TARGET.origin), 'Bearer synthetic-key')
    with pytest.raises(SessionError) as caught:
        asyncio.run(middleware(request, handler))
    assert caught.value.code == 'request_outside_session'
    assert 'Authorization' not in request.headers
    handler.assert_not_awaited()


def test_permitted_discovery_403_stays_a_gap(monkeypatch):
    reply = Mock(status=403)
    handler = AsyncMock(return_value=reply)
    middleware = transport._bound_read(URL(TARGET.origin), 'Bearer synthetic-key')

    async def call_api(method, url, *, header_params):
        request = SimpleNamespace(method=method, url=URL(url), headers=CIMultiDict(header_params), body=b'')
        return await middleware(request, handler)

    client = SimpleNamespace(configuration=SimpleNamespace(host=TARGET.origin), call_api=call_api, close=AsyncMock())
    monkeypatch.setattr(transport, '_open_client', Mock(return_value=client))

    async def run():
        credentials = Credentials('-----BEGIN CERTIFICATE-----\nsynthetic', token='synthetic-key')
        async with open_session(TARGET, credentials) as session:
            found = await discover(session, [ApiResource('', 'pods')])
            evidence = found[ApiResource('', 'pods')]
            gap = evidence.gap(Place('kubernetes', TARGET.account_id, 'workloads', GLOBAL), optional=True)
            assert evidence.state is CapabilityState.DENIED
            assert gap.status is GapStatus.DENIED and not Inventory.of([gap]).is_complete

    asyncio.run(run())
    handler.assert_awaited_once()
    reply.close.assert_called_once()
    reply.read.assert_not_called()
