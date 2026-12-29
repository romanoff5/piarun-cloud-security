"""Bounded per-resource snapshot pagination over the approved projection boundary."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from piarun.model import Gap, GapStatus, Place, Resource
from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.normalize import InvalidProjection, normalize
from piarun.providers.kubernetes.projection import ListRequest, ProjectedListReader, ProjectedPage
from piarun.providers.kubernetes.rbac import require_read

if TYPE_CHECKING:
    from piarun.providers.kubernetes.session import KubernetesSession


_RETRY_DELAYS = (0.25, 0.5)
_MAX_PAGES = 100_000
_READ_ERRORS = {
    'denied': (GapStatus.DENIED, 'ListDenied'), 'unauthenticated': (GapStatus.DENIED, 'ListUnauthenticated'),
    'gone': (GapStatus.FAILED, 'SnapshotExpired'), 'not_found': (GapStatus.FAILED, 'ListEndpointUnavailable'),
    'throttled': (GapStatus.FAILED, 'ListThrottled'), 'timed_out': (GapStatus.FAILED, 'ListTimedOut'),
    'tls_failed': (GapStatus.FAILED, 'ListTlsFailed'),
}


@dataclass(slots=True)
class _Snapshot:
    version: str | None = None
    seen_tokens: set[str] = field(default_factory=set)
    seen_names: set[str] = field(default_factory=set)
    seen_uids: set[str] = field(default_factory=set)

    def accept(self, page: ProjectedPage) -> bool:
        if self.version is not None and page.resource_version != self.version:
            return False
        self.version = page.resource_version
        return True

    def unique(self, resource: Resource) -> bool:
        uid = resource.properties['uid']
        if resource.ref.id in self.seen_names or uid in self.seen_uids:
            return False
        self.seen_names.add(resource.ref.id)
        self.seen_uids.add(uid)
        return True


async def collect_pages(session: KubernetesSession, reader: ProjectedListReader, place: Place,
                        request: ListRequest) -> AsyncGenerator[Resource | Gap, None]:
    """Yield individually validated records and report incomplete scope without erasing prior pages."""
    snapshot = _Snapshot()
    path = request.path
    for _ in range(_MAX_PAGES):
        page = await _read_page(session, reader, request)
        gap = _page_gap(place, path, snapshot, page)
        if gap is not None:
            yield gap
            return
        assert isinstance(page, ProjectedPage)
        for record in _records(place, request, page, snapshot):
            yield record
        token = page.continuation
        if token is None:
            return
        if token in snapshot.seen_tokens:
            yield Gap(place, GapStatus.PARTIAL, 'RepeatedContinuation', path)
            return
        snapshot.seen_tokens.add(token)
        request = replace(request, continuation=token)
    yield Gap(place, GapStatus.PARTIAL, 'PageBudgetExceeded', path)


def _page_gap(place: Place, path: str, snapshot: _Snapshot, page: ProjectedPage | SessionError) -> Gap | None:
    if isinstance(page, SessionError):
        status, reason = _READ_ERRORS.get(page.code, (GapStatus.FAILED, 'ListFailed'))
    elif not _valid_page(page) or not snapshot.accept(page):
        status, reason = GapStatus.FAILED, 'InvalidListPage'
    else:
        return None
    return Gap(place, status if snapshot.version is None else GapStatus.PARTIAL, reason, path)


async def _read_page(session: KubernetesSession, reader: ProjectedListReader,
                     request: ListRequest) -> ProjectedPage | SessionError:
    async def read(_):
        require_read('GET', request.path, request.query)
        return await reader.read_page(request)

    for delay in (*_RETRY_DELAYS, None):
        try:
            return await session.call(read)
        except SessionError as error:
            if delay is None or error.code not in ('throttled', 'timed_out'):
                return error
        await asyncio.sleep(delay)
    raise AssertionError('The final read must return a page or an error.')


def _valid_page(page: ProjectedPage) -> bool:
    return (
        isinstance(page, ProjectedPage)
        and type(page.items) is tuple
        and type(page.resource_version) is str and bool(page.resource_version)
        and (page.continuation is None or type(page.continuation) is str and bool(page.continuation))
        and type(page.complete) is bool
    )


def _records(place: Place, request: ListRequest, page: ProjectedPage, snapshot: _Snapshot):
    invalid = False
    for item in page.items:
        try:
            resource = normalize(place, request, item)
        except InvalidProjection:
            invalid = True
            continue
        marks_partial = place.service in ('workloads', 'identity', 'network') or request.resource.name == 'namespaces'
        if not page.complete and marks_partial:
            resource = replace(resource, properties={**resource.properties, 'projectionComplete': False})
        if snapshot.unique(resource):
            yield resource
        else:
            invalid = True
    if invalid:
        yield Gap(place, GapStatus.PARTIAL, 'InvalidProjectedItem', request.path)
    if not page.complete:
        yield Gap(place, GapStatus.PARTIAL, 'IncompleteProjection', request.path)
