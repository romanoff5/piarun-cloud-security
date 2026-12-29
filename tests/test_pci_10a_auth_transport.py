"""Offline checks at the real pinned SDK's configuration and HTTP boundaries."""

import asyncio
import base64
from datetime import datetime, timedelta, timezone
import logging
import ssl
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import aiohttp
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from kubernetes.aio.client import ApiClient, Configuration
from kubernetes.aio.client.exceptions import ApiException
from multidict import CIMultiDict
import pytest
import yaml
from yarl import URL

from piarun.providers.kubernetes import transport
from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError
from piarun.providers.kubernetes.session import open_session


TARGET = ClusterTarget('scope-a', 'chosen-context', 'https://scope-a.invalid')
CANARY = 'synthetic-sensitive-input'


@pytest.fixture(scope='module')
def pair():
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, 'synthetic CA')])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(1).not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True).sign(key, hashes.SHA256()))
    cert_bytes = cert.public_bytes(serialization.Encoding.PEM)
    key_bytes = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return cert_bytes, key_bytes


def token_credentials(pair, token=CANARY):
    return Credentials(pair[0].decode('ascii'), token=token)


def test_real_clients_isolate_tls_authentication_and_sdk_defaults(pair, monkeypatch):
    configuration_default, client_default = object(), object()
    monkeypatch.setattr(Configuration, '_default', configuration_default)
    monkeypatch.setattr(ApiClient, '_default', client_default)
    monkeypatch.setenv('HTTPS_PROXY', 'http://ambient.invalid')
    monkeypatch.setenv('NETRC', 'never-read')
    other = ClusterTarget('scope-b', 'chosen-context', 'https://scope-b.invalid:8443')

    async def observe(client):
        sdk = client.configuration
        tls = client.rest_client.ssl_context
        auth = await sdk.auth_settings()
        assert tls.check_hostname and tls.verify_mode == ssl.CERT_REQUIRED and tls.keylog_filename is None
        assert sdk.client_session_kwargs['trust_env'] is False and sdk.proxy is None
        assert sdk.ignore_operation_servers
        return sdk.host, auth['BearerToken']['value'], sdk, tls

    async def check():
        async with (open_session(TARGET, token_credentials(pair)) as a,
                    open_session(other, token_credentials(pair, 'different')) as b):
            first, second = await asyncio.gather(a.call(observe), b.call(observe))
            assert a.account.account == 'scope-a' and b.account.account == 'scope-b'
            assert first[:2] == (TARGET.origin, 'Bearer ' + CANARY)
            assert second[:2] == (other.origin, 'Bearer different')
            assert first[2] is not second[2] and first[3] is not second[3]

    asyncio.run(check())
    assert Configuration._default is configuration_default and ApiClient._default is client_default


def test_inline_client_certificate_loads_and_transient_keys_are_removed(pair, monkeypatch, tmp_path):
    monkeypatch.setattr(transport, 'TemporaryDirectory', lambda **kwargs: TemporaryDirectory(dir=tmp_path, **kwargs))
    cert, key = [base64.b64encode(part).decode() for part in pair]
    config = yaml.safe_dump({
        'apiVersion': 'v1', 'kind': 'Config',
        'clusters': [{'name': 'c', 'cluster': {'server': TARGET.origin, 'certificate-authority-data': cert}}],
        'users': [{'name': 'u', 'user': {'client-certificate-data': cert, 'client-key-data': key}}],
        'contexts': [{'name': TARGET.context, 'context': {'cluster': 'c', 'user': 'u'}}],
    }).encode()

    async def check(client):
        assert client.configuration.cert_file is None and client.configuration.key_file is None
        assert not await client.configuration.auth_settings()
        assert not list(tmp_path.iterdir())

    async def run():
        async with open_session(TARGET, config) as session:
            await session.call(check)

    asyncio.run(run())
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(('flags', 'code'), [('keylog', 'unsafe_tls_environment'), ('bad-ca', 'invalid_tls_configuration')])
def test_bad_trust_or_key_logging_cannot_open_a_client(pair, monkeypatch, tmp_path, flags, code):
    path = tmp_path / 'unused-output'
    if flags == 'keylog':
        monkeypatch.setenv('SSLKEYLOGFILE', str(path))
    ca = pair[0].decode() if flags == 'keylog' else '-----BEGIN CERTIFICATE-----\ninvalid\n-----END CERTIFICATE-----'

    async def run():
        with pytest.raises(SessionError) as caught:
            async with open_session(TARGET, Credentials(ca, token=CANARY)):
                pytest.fail('invalid TLS configuration opened')
        assert caught.value.code == code and caught.value.__context__ is None

    asyncio.run(run())
    assert not path.exists()


def test_sdk_version_drift_is_rejected_before_client_construction(pair, monkeypatch):
    monkeypatch.setattr(transport.kubernetes, '__version__', '0.0.0')
    construct = Mock(side_effect=AssertionError('unexpected version reached SDK construction'))
    monkeypatch.setattr(transport, 'ApiClient', construct)

    async def run():
        with pytest.raises(SessionError, match='37.0.3') as caught:
            async with open_session(TARGET, token_credentials(pair)):
                pytest.fail('unsupported SDK version opened')
        assert caught.value.code == 'sdk_unavailable'

    asyncio.run(run())
    construct.assert_not_called()


@pytest.mark.parametrize(('method', 'url'), [('POST', TARGET.origin), ('GET', 'https://foreign.invalid')])
def test_real_http_middleware_blocks_unapproved_requests_and_closes_pool(pair, monkeypatch, method, url):
    connect = AsyncMock(side_effect=AssertionError('a rejected request reached the connector'))
    monkeypatch.setattr(aiohttp.TCPConnector, 'connect', connect)
    pools = []

    async def read(client):
        try:
            return await client.call_api(method, url + '/version')
        finally:
            pools.append(client.rest_client.pool_manager)

    async def run():
        async with open_session(TARGET, token_credentials(pair)) as session:
            with pytest.raises(SessionError, match='read-only scope' if method == 'POST' else 'approved HTTPS origin'):
                await session.call(read)
        assert pools[0].closed and not pools[0].trust_env

    asyncio.run(run())
    connect.assert_not_awaited()


@pytest.mark.parametrize(('status', 'code'), [(302, 'redirect_refused'), (401, 'unauthenticated'), (403, 'denied')])
def test_transport_closes_rejected_response_before_sdk_decodes_it(status, code):
    response = Mock(status=status, headers={'location': 'https://foreign.invalid/' + CANARY})
    handler = AsyncMock(return_value=response)
    middleware = transport._bound_read(URL(TARGET.origin))
    request = SimpleNamespace(method='GET', url=URL(TARGET.origin + '/version'), headers=CIMultiDict(), body=b'')
    with pytest.raises(SessionError) as error:
        asyncio.run(middleware(request, handler))
    assert error.value.code == code and CANARY not in str(error.value)
    response.close.assert_called_once()
    response.read.assert_not_called()


def test_transport_rejects_replaced_or_duplicate_authorization():
    bearer = 'Bearer ' + CANARY
    handler = AsyncMock(return_value=Mock(status=200))
    middleware = transport._bound_read(URL(TARGET.origin), bearer)
    request = SimpleNamespace(method='GET', url=URL(TARGET.origin + '/version'), headers=CIMultiDict(), body=b'')
    asyncio.run(middleware(request, handler))
    assert request.headers['Authorization'] == bearer
    handler.reset_mock()
    request.headers.add('Authorization', 'Basic unsupported')
    with pytest.raises(SessionError, match='override'):
        asyncio.run(middleware(request, handler))
    handler.assert_not_awaited()


@pytest.mark.parametrize(('failure', 'code'), [
    (ssl.SSLCertVerificationError('hostname mismatch ' + CANARY), 'tls_failed'),
    (ssl.SSLError('certificate expired ' + CANARY), 'tls_failed'),
    (ApiException(status=401, reason='expired bearer ' + CANARY), 'unauthenticated'),
    (ValueError(CANARY), 'request_failed'),
])
def test_transport_errors_and_log_messages_never_expose_credential_material(pair, caplog, failure, code):
    caplog.set_level(logging.DEBUG)

    async def run():
        async with open_session(TARGET, token_credentials(pair)) as session:
            with pytest.raises(SessionError) as caught:
                await session.call(AsyncMock(side_effect=failure))
            assert caught.value.code == code and caught.value.__context__ is None
            assert CANARY not in str(caught.value) and CANARY not in repr(caught.value)

    asyncio.run(run())
    assert CANARY not in caplog.text
