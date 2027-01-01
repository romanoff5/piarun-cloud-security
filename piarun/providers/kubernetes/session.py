"""Run-scoped client lifecycle for the independent Kubernetes adapter."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Coroutine
from contextlib import asynccontextmanager
from datetime import datetime
from functools import partial
import sys
from typing import TYPE_CHECKING, TypeVar

from piarun.model import Place
from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError, check_expiry
from piarun.providers.kubernetes.list_reader import FilteredListReader
from piarun.providers.kubernetes.projection import ProjectedListReader
from piarun.providers.kubernetes.request_retry import RetryBudget

if TYPE_CHECKING:
    from piarun.providers.kubernetes.transport import SdkOperation, SdkTransport


T = TypeVar('T')


class KubernetesSession:
    """An account and client that share one request budget for the lifetime of a scan."""

    def __init__(self, target: ClusterTarget, transport: SdkTransport, parallel: int, timeout: float,
                 expires_at: datetime | None):
        self.account = Place('kubernetes', target.account_id)
        self._target = target
        self._transport = transport
        self._budget = asyncio.Semaphore(parallel)
        self._retries = RetryBudget()
        self._timeout = timeout
        self._expires_at = expires_at
        self._requests: set[asyncio.Task] = set()
        self._closing: asyncio.Task | None = None

    @property
    def origin(self) -> str:
        """The exact approved HTTPS origin used by this session."""
        return self._target.origin

    def filtered_lists(self) -> ProjectedListReader:
        """A reader for the object lists of this cluster, which keeps the approved fields only."""
        if self._closing is not None:
            raise SessionError('session_closed')
        return FilteredListReader(self._target, self._transport.list_client())

    async def call(self, operation: SdkOperation[T]) -> T:
        """Run one adapter SDK operation, including its response read, within the session limits."""
        async with self._budget:
            if self._closing is not None:
                raise SessionError('session_closed')
            check_expiry(self._expires_at)
            return await self._tracked(self._transport.call(operation, self._timeout))

    async def read(self, operation: SdkOperation[T]) -> T:
        """Retry one approved read while releasing the concurrency slot between attempts."""
        if self._closing is not None:
            raise SessionError('session_closed')
        return await self._tracked(self._retries.read(partial(self.call, operation)))

    async def _tracked(self, operation: Coroutine[None, None, T]) -> T:
        request = asyncio.create_task(operation)
        self._requests.add(request)
        try:
            return await request
        finally:
            self._requests.discard(request)

    async def aclose(self) -> None:
        """Cancel and drain active operations before closing the SDK session."""
        if self._closing is None:
            self._closing = asyncio.create_task(self._finish())
        try:
            await asyncio.shield(self._closing)
        except asyncio.CancelledError:
            await asyncio.shield(self._closing)
            raise

    async def _finish(self) -> None:
        requests = tuple(self._requests)
        for request in requests:
            request.cancel()
        await asyncio.gather(*requests, return_exceptions=True)
        await self._transport.close()


@asynccontextmanager
async def open_session(target: ClusterTarget, authorized: bytes | Credentials, *, parallel: int = 1,
                       timeout: float = 30) -> AsyncIterator[KubernetesSession]:
    """Open using authorized kubeconfig bytes or explicit credentials. Perform no API call on entry."""
    _check_limits(parallel, timeout)
    material = _resolve(authorized, target)
    material.validate()
    transport = _sdk(target, material, parallel)
    session = KubernetesSession(target, transport, parallel, timeout, material.expires_at)
    try:
        yield session
    finally:
        await session.aclose()


def _check_limits(parallel: int, timeout: float) -> None:
    if type(parallel) is not int or parallel < 1:
        raise SessionError('invalid_limits')
    if type(timeout) not in (int, float) or not 0 < timeout <= sys.float_info.max:
        raise SessionError('invalid_limits')


def _resolve(authorized: bytes | Credentials, target: ClusterTarget) -> Credentials:
    if isinstance(authorized, Credentials):
        return authorized
    try:
        from piarun.providers.kubernetes.kubeconfig import selected_credentials
    except ImportError:
        pass
    else:
        return selected_credentials(authorized, target)
    raise SessionError('sdk_unavailable')


def _sdk(target: ClusterTarget, material: Credentials, parallel: int) -> SdkTransport:
    try:
        from piarun.providers.kubernetes.transport import SdkTransport
    except ImportError:
        pass
    else:
        return SdkTransport(target, material, parallel)
    raise SessionError('sdk_unavailable')
