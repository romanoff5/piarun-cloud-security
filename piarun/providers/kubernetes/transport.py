"""Pinned async SDK boundary. Each session has its own TLS and HTTP configuration."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from functools import partial
import os
from pathlib import Path
import ssl
from tempfile import TemporaryDirectory
from typing import TypeVar

import aiohttp
import kubernetes
from kubernetes.aio.client import ApiClient, Configuration
from kubernetes.aio.client.exceptions import ApiException
from yarl import URL

from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError
from piarun.providers.kubernetes.rbac import require_collection_read, require_metadata_read
from piarun.providers.kubernetes.request_retry import http_failure


SDK_VERSION = '37.0.3'
T = TypeVar('T')
SdkOperation = Callable[[ApiClient], Awaitable[T]]
ReadGuard = Callable[..., None]


class SdkTransport:
    def __init__(self, target: ClusterTarget, material: Credentials, parallel: int):
        self._client: ApiClient | None = _open_client(target, material, parallel, require_metadata_read)
        self._open_lists = partial(_open_client, target, material, parallel, require_collection_read)
        self._lists: ApiClient | None = None

    async def call(self, operation: SdkOperation[T], timeout: float) -> T:
        client = self._client
        if client is None:
            raise SessionError('session_closed')
        try:
            async with asyncio.timeout(timeout):
                return await operation(client)
        except Exception as error:
            failure = _request_failure(error)
        raise failure

    def list_client(self) -> ApiClient:
        """The client that may fetch object lists. Only the list filter may hold it."""
        if self._client is None:
            raise SessionError('session_closed')
        if self._lists is None:
            self._lists = self._open_lists()
        return self._lists

    async def close(self) -> None:
        clients = [client for client in (self._client, self._lists) if client is not None]
        self._client = self._lists = None
        results = await asyncio.gather(*(client.close() for client in clients), return_exceptions=True)
        if any(isinstance(result, Exception) for result in results):
            raise SessionError('client_close_failed')


def _open_client(target: ClusterTarget, material: Credentials, parallel: int, guard: ReadGuard) -> ApiClient:
    if kubernetes.__version__ != SDK_VERSION:
        raise SessionError('sdk_unavailable')
    # The SDK uses ssl.create_default_context, which would open this path during construction.
    if os.environ.get('SSLKEYLOGFILE'):
        raise SessionError('unsafe_tls_environment')
    try:
        with _client_files(material) as (cert, key):
            bearer = f'Bearer {material.token}' if material.token is not None else None
            config = Configuration(
                host=target.origin, ca_cert_data=material.ca_pem, cert_file=cert, key_file=key,
                api_key={'BearerToken': material.token} if material.token is not None else {},
                api_key_prefix={'BearerToken': 'Bearer'}, verify_ssl=True, ignore_operation_servers=True,
                connection_pool_maxsize=parallel, tcp_connector_limit_per_host=parallel,
                client_session_kwargs={
                    'trust_env': False, 'cookie_jar': aiohttp.DummyCookieJar(),
                    'middlewares': (_bound_read(URL(target.origin), bearer, guard),),
                },
            )
            client = ApiClient(config)
            config.cert_file = config.key_file = None
            return client
    except (ssl.SSLError, ValueError):
        code = 'invalid_tls_configuration'
    except Exception:
        code = 'client_start_failed'
    raise SessionError(code)


@contextmanager
def _client_files(material: Credentials) -> Iterator[tuple[str | None, str | None]]:
    if material.client_cert is None:
        yield None, None
        return
    assert material.client_key is not None
    # OpenSSL requires paths for client chains. The SDK loads them synchronously in its constructor.
    with TemporaryDirectory(prefix='piarun-client-') as directory:
        cert, key = Path(directory) / 'certificate', Path(directory) / 'private'
        cert.write_bytes(material.client_cert)
        key.write_bytes(material.client_key)
        yield str(cert), str(key)


def _bound_read(origin: URL, bearer: str | None = None,
                guard: ReadGuard = require_metadata_read) -> aiohttp.ClientMiddlewareType:
    async def read(request, handler):
        if request.url.origin() != origin:
            raise SessionError('request_outside_session')
        hosts = request.headers.getall('Host', [])
        if hosts and hosts != [request.url.host_port_subcomponent]:
            raise SessionError('request_outside_session')
        guard(request.method, request.url.raw_path, request.url.raw_query_string,
              headers=request.headers, has_body=bool(request.body))
        supplied = request.headers.getall('Authorization', [])
        if supplied and supplied != [bearer]:
            raise SessionError('credential_override')
        if bearer is not None:
            request.headers['Authorization'] = bearer
        response = await _send_once(request, handler)
        if response.status >= 300:
            failure = http_failure(response.status, getattr(response, 'headers', None))
            response.close()
            raise failure
        return response

    return read


async def _send_once(request, handler):
    # aiohttp can replay idempotent methods on these connection errors. The scan owns the retry budget.
    try:
        return await handler(request)
    except (aiohttp.ClientOSError, aiohttp.ServerDisconnectedError) as error:
        failure = _request_failure(error)
    raise failure


def _request_failure(error: Exception) -> SessionError:
    if isinstance(error, SessionError):
        return SessionError(error.code, retry_after=error.retry_after)
    if isinstance(error, (ssl.SSLError, aiohttp.ClientSSLError, aiohttp.ServerFingerprintMismatch)):
        return SessionError('tls_failed')
    if isinstance(error, TimeoutError):
        return SessionError('timed_out')
    if isinstance(error, (ConnectionError, aiohttp.ClientConnectionError)):
        return SessionError('connection_failed')
    if isinstance(error, ApiException) and type(error.status) is int:
        return http_failure(error.status, error.headers)
    return SessionError('request_failed')
