"""Bounded request attempts with Azure Identity and an injected asynchronous transport."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import math
import re

from piarun.model import GapStatus
from piarun.providers.azure.credentials import AzureCredential
from piarun.providers.azure.manifest import Destination, ReadSpec
from piarun.providers.azure.options import AzureError
from piarun.providers.azure.transport import HttpRequest, HttpResponse, InvalidHttpResponse, ResponseTooLarge, Transport


@dataclass(frozen=True, slots=True)
class OperationLimits:
    """Bound in-flight requests, retries, pagination time and retained response evidence."""

    parallel: int = 8
    attempts: int = 4
    retries: int = 12
    max_retry_delay: float = 30
    attempt_timeout: float = 60
    pages: int = 4096
    response_bytes: int = 8 * 1024 * 1024
    evidence_bytes: int = 128 * 1024 * 1024

    def __post_init__(self) -> None:
        counts = (self.parallel, self.attempts, self.pages, self.response_bytes, self.evidence_bytes)
        if any(type(value) is not int or value < 1 for value in counts):
            raise AzureError('invalid_operation_limits')
        if type(self.retries) is not int or self.retries < 0:
            raise AzureError('invalid_operation_limits')
        for value in (self.max_retry_delay, self.attempt_timeout):
            if type(value) not in (int, float) or not 0 < value <= 3600 or not math.isfinite(value):
                raise AzureError('invalid_operation_limits')


@dataclass(slots=True)
class RetryBudget:
    remaining: int


@dataclass(frozen=True, slots=True)
class Failure:
    code: str
    status: GapStatus = GapStatus.FAILED


_TRANSIENT = frozenset({408, 429, 500, 502, 503, 504})
_SAFE_AUTH_CODES = frozenset({
    'credential_closed', 'credential_unavailable', 'authentication_failed', 'invalid_token_audience',
})
Sleep = Callable[[float], Awaitable[None]]


def _delay(retry_after: str | None, attempt: int, maximum: float) -> float | None:
    if retry_after is None or not isinstance(retry_after, str) or len(retry_after) > 128:
        return min(2 ** min(attempt, 10), maximum)
    if re.fullmatch(r'[0-9]+', retry_after):
        seconds = int(retry_after)
        return float(seconds) if seconds <= maximum else None
    try:
        retry_at = parsedate_to_datetime(retry_after)
    except (TypeError, ValueError, OverflowError):
        return min(2 ** min(attempt, 10), maximum)
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=timezone.utc)
    seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()
    return max(0.0, seconds) if seconds <= maximum else None


def _status(response: HttpResponse, spec: ReadSpec) -> Failure:
    if response.status in (401, 403):
        return Failure('authentication_denied' if response.status == 401 else 'permission_denied', GapStatus.DENIED)
    if response.status == 404:
        return Failure(spec.not_found)
    if 300 <= response.status < 400:
        return Failure('redirect_rejected')
    return Failure('unexpected_http_status')


def _validate_response(response: HttpResponse, cap: int) -> HttpResponse | Failure:
    if not isinstance(response, HttpResponse) or type(response.status) is not int:
        return Failure('malformed_response')
    if not isinstance(response.body, bytes):
        return Failure('malformed_response')
    if len(response.body) > cap:
        return Failure('response_limit')
    return response

class Requester:
    def __init__(self, credential: AzureCredential, transport: Transport, limits: OperationLimits, sleep: Sleep):
        self._credential = credential
        self._transport = transport
        self._limits = limits
        self._sleep = sleep
        self._parallel = asyncio.Semaphore(limits.parallel)
        self.run_semaphore: asyncio.Semaphore | None = None

    async def _exchange(self, spec: ReadSpec, destination: Destination, cap: int) -> HttpResponse:
        async with asyncio.timeout(self._limits.attempt_timeout):
            authorization = await self._credential.authorization(spec.audience)
            return await self._transport.send(HttpRequest(spec.method, destination.url, authorization, cap))

    async def _bounded_exchange(self, spec: ReadSpec, destination: Destination, cap: int) -> HttpResponse:
        async with self._parallel:
            if self.run_semaphore is None:
                return await self._exchange(spec, destination, cap)
            async with self.run_semaphore:
                return await self._exchange(spec, destination, cap)

    async def _attempt(self, spec: ReadSpec, destination: Destination, cap: int) -> HttpResponse | Failure:
        try:
            response = await self._bounded_exchange(spec, destination, cap)
        except AzureError as error:
            if error.code in {'managed_identity_environment_unsupported', 'cli_event_loop_unsupported'}:
                return Failure(error.code, GapStatus.UNSUPPORTED)
            code = error.code if error.code in _SAFE_AUTH_CODES else 'transport_failed'
            return Failure(code)
        except ResponseTooLarge:
            return Failure('response_limit')
        except InvalidHttpResponse:
            return Failure('malformed_response')
        except TimeoutError:
            return Failure('request_timeout')
        except Exception:
            return Failure('transport_failed')
        return _validate_response(response, cap)

    async def send(self, spec: ReadSpec, destination: Destination, cap: int, budget: RetryBudget) -> HttpResponse | Failure:
        for attempt in range(self._limits.attempts):
            response = await self._attempt(spec, destination, cap)
            if isinstance(response, Failure) or response.status == 200:
                return response
            if response.status not in _TRANSIENT:
                return _status(response, spec)
            delay = _delay(response.retry_after, attempt, self._limits.max_retry_delay)
            if delay is None or budget.remaining == 0 or attempt + 1 == self._limits.attempts:
                return Failure('retry_budget_exhausted')
            budget.remaining -= 1
            await self._sleep(delay)
        return Failure('retry_budget_exhausted')