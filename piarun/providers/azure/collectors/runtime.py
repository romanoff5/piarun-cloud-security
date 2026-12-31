"""Run admitted Azure inventory requests using the foundation's bounded requester."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from piarun.model import Gap, GapStatus, Place, ResourceRef, Resource
from piarun.providers.azure.collectors.pages import Page, parse_page
from piarun.providers.azure.collectors.routes import Route
from piarun.providers.azure.credentials import AzureCredential
from piarun.providers.azure.http import AzureHttpTransport
from piarun.providers.azure.manifest import Destination
from piarun.providers.azure.options import AzureError
from piarun.providers.azure.request import Failure, OperationLimits, Requester, RetryBudget, Sleep
from piarun.providers.azure.transport import HttpRequest, Transport
from piarun.providers.run_context import get_current_run_context


_ALLOWED_DESTINATION: ContextVar[Destination | None] = ContextVar('azure_collector_destination', default=None)


class CollectorHttpTransport(AzureHttpTransport):
    """The reviewed GET transport, restricted to the currently admitted destination."""

    def _destination_allowed(self, request: HttpRequest) -> bool:
        admitted = _ALLOWED_DESTINATION.get()
        return admitted is not None and request.url == admitted.url


@dataclass(frozen=True, slots=True)
class ReadTarget:
    route: Route
    place: Place
    parent: ResourceRef | None = None

    @property
    def label(self) -> str:
        key = self.route.operation.key
        if self.parent is not None:
            return f'{key}:{self.parent.id}'
        if self.route.source_scope.startswith('/providers/'):
            return f'{key}:{self.route.source_scope}'
        return key

    def gap(self, failure: Failure, *, partial: bool = False) -> Gap:
        status = GapStatus.PARTIAL if partial else failure.status
        return Gap(self.place, status, failure.code, self.label)


@dataclass(slots=True)
class _Read:
    retry_budget: RetryBudget
    remaining: int
    records: dict[str, Resource] = field(default_factory=dict)
    cursors: set[bytes] = field(default_factory=set)
    issues: set[str] = field(default_factory=set)

    def accept(self, page: Page, target: ReadTarget) -> None:
        self.issues.update(page.issues)
        for record in page.records:
            identity = record.ref.id
            if not target.route.operation.graph:
                identity = identity.casefold()
            if identity in self.records:
                self.issues.add('duplicate_resource_id')
            else:
                self.records[identity] = record

    def result(self, target: ReadTarget, failure: Failure | None = None) -> tuple[Resource | Gap, ...]:
        issues = sorted(self.issues - ({failure.code} if failure else set()))
        gaps = [target.gap(Failure(code), partial=bool(self.records)) for code in issues]
        if failure is not None:
            gaps.append(target.gap(failure, partial=bool(self.records)))
        resources = sorted(self.records.values(), key=lambda record: record.ref.sort_key())
        return (*resources, *gaps)


class CollectorRuntime:
    """One inventory stream's credential, transport and request budgets."""

    def __init__(self, credential: AzureCredential, transport: Transport, limits: OperationLimits, sleep: Sleep):
        self._credential = credential
        self._transport = transport
        self._limits = limits
        self._requester = Requester(credential, transport, limits, sleep)
        context = get_current_run_context()
        if context is not None and context.provider == 'azure':
            self._requester.run_semaphore = context.api_semaphore

    async def read(self, target: ReadTarget) -> tuple[Resource | Gap, ...]:
        if target.route.operation.graph and not self._credential.tenant_bound:
            return (target.gap(Failure('graph_credential_not_tenant_bound', GapStatus.UNSUPPORTED)),)
        state = _Read(RetryBudget(self._limits.retries), self._limits.evidence_bytes)
        destination = target.route.initial()
        for _ in range(self._limits.pages):
            result = await self._page(target, destination, state)
            if isinstance(result, Failure):
                return state.result(target, result)
            if result is None:
                return state.result(target)
            destination = result
        return state.result(target, Failure('page_limit'))

    async def _page(self, target: ReadTarget, destination: Destination, state: _Read) -> Destination | Failure | None:
        cap = min(self._limits.response_bytes, state.remaining)
        if cap <= 0:
            return Failure('evidence_limit')
        token = _ALLOWED_DESTINATION.set(destination)
        try:
            response = await self._requester.send(target.route.spec, destination, cap, state.retry_budget)
        finally:
            _ALLOWED_DESTINATION.reset(token)
        if isinstance(response, Failure):
            return response
        state.remaining -= len(response.body)
        try:
            page = parse_page(target.route, target.place, target.parent, response.body)
            state.accept(page, target)
            if page.continuation is not None:
                return self._next(target.route, page.continuation, state)
        except AzureError as error:
            return Failure(error.code)
        return None

    @staticmethod
    def _next(route: Route, link: str, state: _Read) -> Destination:
        destination = route.continuation(link)
        if destination.cursor_digest is None or destination.cursor_digest in state.cursors:
            raise AzureError('repeated_continuation')
        state.cursors.add(destination.cursor_digest)
        return destination

    async def _close(self) -> None:
        results = await asyncio.gather(self._transport.aclose(), self._credential.aclose(), return_exceptions=True)
        if any(isinstance(result, BaseException) for result in results):
            raise AzureError('operation_handles_close_failed')

    @asynccontextmanager
    async def lifecycle(self) -> AsyncIterator['CollectorRuntime']:
        try:
            yield self
        finally:
            closing = asyncio.create_task(self._close())
            try:
                await asyncio.shield(closing)
            except asyncio.CancelledError:
                await closing
                raise
