"""Bound retries and sanitized retry hints for approved read operations."""

from __future__ import annotations

from asyncio import sleep
from collections.abc import Awaitable, Callable, Mapping
from random import uniform
from typing import TypeVar

from piarun.providers.kubernetes.auth import SessionError


T = TypeVar('T')
_ATTEMPTS = 3
MAX_RETRY_AFTER = 5
MAX_SCAN_BACKOFF = 10.0
_RETRYABLE = frozenset({'throttled', 'timed_out', 'server_unavailable', 'connection_failed'})
_HTTP_ERRORS = {
    401: 'unauthenticated', 403: 'denied', 404: 'not_found', 410: 'gone', 429: 'throttled',
    500: 'server_unavailable', 502: 'server_unavailable', 503: 'server_unavailable', 504: 'server_unavailable',
}


def _retry_after(value: object) -> int | None:
    if type(value) is not str or not value.isascii() or not value.isdecimal():
        return None
    seconds = value.lstrip('0')
    if len(seconds) > 1:
        return MAX_RETRY_AFTER + 1
    return int(seconds or '0')


def http_failure(status: int, headers: object = None) -> SessionError:
    if 300 <= status < 400:
        return SessionError('redirect_refused')
    hint = headers.get('Retry-After') if isinstance(headers, Mapping) else None
    return SessionError(_HTTP_ERRORS.get(status, 'request_failed'), retry_after=_retry_after(hint))


class RetryBudget:
    """Reserve at most ten seconds of scheduled backoff across a scan."""

    def __init__(self) -> None:
        self.remaining = MAX_SCAN_BACKOFF

    async def read(self, attempt: Callable[[], Awaitable[T]]) -> T:
        for index in range(_ATTEMPTS):
            try:
                return await attempt()
            except SessionError as error:
                if index + 1 == _ATTEMPTS or error.code not in _RETRYABLE:
                    raise
                delay = self._reserve(index, error.retry_after)
                if delay is None:
                    raise
            await sleep(delay)
        raise AssertionError('The last attempt must return or raise.')

    def _reserve(self, index: int, retry_after: int | None) -> float | None:
        if retry_after is not None and retry_after > MAX_RETRY_AFTER:
            return None
        upper = 0.25 * 2 ** index
        delay = max(uniform(upper / 2, upper), retry_after or 0)
        if delay > self.remaining:
            return None
        self.remaining -= delay
        return delay
