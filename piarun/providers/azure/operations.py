"""Run-owned Azure reading lifecycle and partial evidence from bounded pages."""

import asyncio
from dataclasses import dataclass, field

from piarun.model import Gap, GapStatus, Place
from piarun.providers.azure.credentials import AzureCredential
from piarun.providers.azure.evidence import Subscription, parse_page
from piarun.providers.azure.manifest import (
    OPERATIONS, EvidenceScope, ReadOperation, ReadSpec, continuation_destination, initial_destination,
)
from piarun.providers.azure.options import PUBLIC, AzureError, identifier
from piarun.providers.azure.request import Failure, OperationLimits, Requester, RetryBudget, Sleep
from piarun.providers.azure.transport import Transport
from piarun.providers.run_context import get_current_run_context


@dataclass(frozen=True, slots=True)
class ReadResult:
    records: tuple[Subscription, ...] = ()
    gap: Gap | None = None

    @property
    def complete(self) -> bool:
        return self.gap is None


@dataclass(slots=True)
class _Read:
    operation: ReadOperation
    place: Place
    records: list[Subscription] = field(default_factory=list)
    pages: int = 0

    def finish(self, failure: Failure | None = None) -> ReadResult:
        if failure is None:
            return ReadResult(tuple(self.records))
        status = GapStatus.PARTIAL if self.pages or self.records else failure.status
        return ReadResult(tuple(self.records), Gap(self.place, status, failure.code, self.operation.value))


class AzureOperations:
    """One-use async context that owns and closes a credential and HTTP transport."""

    def __init__(self, credential: AzureCredential, transport: Transport, limits: OperationLimits = OperationLimits(),
                 *, sleep: Sleep = asyncio.sleep):
        self._credential = credential
        self._transport = transport
        self._limits = limits
        self._requester = Requester(credential, transport, limits, sleep)
        self._active: set[asyncio.Task] = set()
        self._opened = False
        self._close_task: asyncio.Task | None = None
        self._context = None

    @property
    def tenant_id(self) -> str:
        return self._credential.tenant_id

    @property
    def parallel(self) -> int:
        return self._limits.parallel

    async def __aenter__(self) -> 'AzureOperations':
        if self._opened or self._close_task is not None:
            raise AzureError('operations_already_used')
        context = get_current_run_context()
        if context is not None and context.provider == 'azure':
            self._context = context
            self._requester.run_semaphore = context.api_semaphore
        self._opened = True
        return self

    async def __aexit__(self, kind, value, traceback) -> None:
        try:
            await self.aclose()
        except AzureError:
            if kind is None:
                raise

    async def aclose(self) -> None:
        """Stop admitting requests, drain in-flight tasks and close both handles."""
        self._opened = False
        if self._close_task is None:
            self._close_task = asyncio.create_task(self._close())
        cancelled = False
        while not self._close_task.done():
            try:
                await asyncio.shield(self._close_task)
            except asyncio.CancelledError:
                cancelled = True
            except AzureError:
                if not cancelled:
                    raise
        if cancelled:
            raise asyncio.CancelledError
        self._close_task.result()

    async def _close(self) -> None:
        pending = tuple(self._active)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        results = await asyncio.gather(self._transport.aclose(), self._credential.aclose(), return_exceptions=True)
        if any(isinstance(result, BaseException) for result in results):
            raise AzureError('operation_handles_close_failed')

    async def read(self, operation: ReadOperation, place: Place, *, subscription_id: str | None = None) -> ReadResult:
        if not self._opened:
            raise AzureError('operations_not_open')
        if not isinstance(operation, ReadOperation):
            raise AzureError('invalid_read_operation')
        task = asyncio.create_task(self._read(operation, place, subscription_id))
        self._active.add(task)
        if self._context is not None:
            self._context.track_future(task)
        try:
            return await task
        finally:
            self._active.discard(task)

    async def _read(self, operation: ReadOperation, place: Place, subscription_id: str | None) -> ReadResult:
        spec = OPERATIONS[operation]
        state = _Read(operation, place)
        failure = self._admit(spec, place, subscription_id)
        if failure is not None:
            return state.finish(failure)
        destination = initial_destination(spec, subscription_id)
        cursors: set[bytes | None] = set()
        budget = RetryBudget(self._limits.retries)
        remaining = self._limits.evidence_bytes
        for _ in range(self._limits.pages):
            response = await self._requester.send(spec, destination, min(self._limits.response_bytes, remaining), budget)
            if isinstance(response, Failure):
                return state.finish(response)
            remaining -= len(response.body)
            page = parse_page(response.body, paginated=spec.paginated)
            state.records.extend(page.records)
            if page.malformed:
                return state.finish(Failure('malformed_response'))
            state.pages += 1
            if page.continuation is None:
                return state.finish()
            if remaining == 0:
                return state.finish(Failure('evidence_limit'))
            try:
                destination = continuation_destination(spec, page.continuation)
            except AzureError:
                return state.finish(Failure('invalid_continuation'))
            if destination.cursor_digest in cursors:
                return state.finish(Failure('repeated_continuation'))
            cursors.add(destination.cursor_digest)
        return state.finish(Failure('page_limit'))

    def _admit(self, spec: ReadSpec, place: Place, subscription_id: str | None) -> Failure | None:
        if not spec.supported:
            return Failure('operation_unsupported', GapStatus.UNSUPPORTED)
        self._check_place(spec, place, subscription_id)
        if spec.evidence_scope == EvidenceScope.TENANT_SUBSCRIPTIONS and not self._credential.tenant_bound:
            return Failure('tenant_binding_unavailable', GapStatus.UNSUPPORTED)
        return None

    def _check_place(self, spec: ReadSpec, place: Place, subscription_id: str | None) -> None:
        if place.provider != 'azure' or place.partition not in (None, PUBLIC.name):
            raise AzureError('invalid_operation_place')
        expected = self.tenant_id
        if spec.evidence_scope == EvidenceScope.SUBSCRIPTION:
            expected = identifier(subscription_id, 'invalid_subscription_id')
        if place.account.casefold() != expected.casefold():
            raise AzureError('operation_place_mismatch')
