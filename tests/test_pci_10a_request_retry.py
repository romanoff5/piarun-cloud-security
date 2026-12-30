"""Bounded retries on version, discovery and snapshot pages through the real request contract."""

import asyncio
from collections import deque
from datetime import datetime, timedelta, timezone
import ssl
from unittest.mock import AsyncMock

from kubernetes.aio.client.exceptions import ApiException
import pytest

from piarun.model import GLOBAL, Place
from piarun.providers.kubernetes.auth import Credentials, SessionError
from piarun.providers.kubernetes.cluster_version import server_version
from piarun.providers.kubernetes.discovery import discover
from piarun.providers.kubernetes.request_retry import http_failure
from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_collection import PODS_A, Reader, collect, item, page
from tests.test_pci_10a_discovery import (
    AUTH, DEPLOYMENTS, TARGET, SyntheticSdk, aggregate, group, legacy_list, paths, resource,
)


CLUSTER = Place('kubernetes', TARGET.account_id, 'cluster', GLOBAL)
AGGREGATE = aggregate(group('apps', resource('deployments')))
FALLBACK = aggregate(group('apps', freshness='Stale'))
VERSION = {'gitVersion': 'v1.37.4'}
SUCCESSES = {'/version': VERSION, '/apis': AGGREGATE, '/apis/apps/v1': legacy_list('apps/v1', ('deployments', True))}
TRANSIENT = (
    pytest.param(lambda: ApiException(status=429), 'Throttled', id='429'),
    pytest.param(lambda: ApiException(status=503), 'ServerUnavailable', id='503'),
    pytest.param(TimeoutError, 'TimedOut', id='timeout'),
    pytest.param(ConnectionError, 'ConnectionFailed', id='connection'),
)


@pytest.fixture
def backoff(monkeypatch):
    waiting = AsyncMock()
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.sleep', waiting)
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.uniform', lambda lower, upper: upper)
    return waiting


class QueuedSdk(SyntheticSdk):
    def __init__(self, path, replies):
        super().__init__({'/apis': FALLBACK})
        self.path = path
        self.queue = deque(replies)

    async def call_api(self, method, url, *, header_params):
        if url == TARGET.origin + self.path:
            self.responses[self.path] = self.queue.popleft()
        return await super().call_api(method, url, header_params=header_params)


def perform(monkeypatch, path, replies):
    sdk = QueuedSdk(path, replies)
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', lambda *_: sdk)

    async def run():
        async with open_session(TARGET, AUTH) as session:
            if path == '/version':
                return await server_version(session, CLUSTER)
            return (await discover(session, [DEPLOYMENTS]))[DEPLOYMENTS]

    result = asyncio.run(run())
    sdk.close.assert_awaited_once()
    return result, paths(sdk.calls).count(path)


@pytest.mark.parametrize('path', tuple(SUCCESSES))
@pytest.mark.parametrize(('failure', 'reason'), TRANSIENT)
def test_metadata_reads_retry_and_report_exhaustion(monkeypatch, backoff, path, failure, reason):
    observed, count = perform(monkeypatch, path, [failure(), SUCCESSES[path]])
    if path == '/version':
        assert observed.value == VERSION['gitVersion']
    else:
        assert observed.gap(CLUSTER) is None
    assert count == 2
    backoff.assert_awaited_once_with(0.25)
    backoff.reset_mock()
    missing, count = perform(monkeypatch, path, [failure(), failure(), failure()])
    assert missing.reason == ('Version' if path == '/version' else 'Discovery') + reason
    assert count == 3 and [call.args[0] for call in backoff.await_args_list] == [0.25, 0.5]


@pytest.mark.parametrize(('failure', 'reason'), TRANSIENT)
@pytest.mark.parametrize('later_page', (False, True))
def test_retry_preserves_snapshot_page_continuation(monkeypatch, backoff, failure, reason, later_page):
    start = [page(item('first', 'a', 'team-a', spec={}), continuation='next')] if later_page else []
    end = page(item('last', 'b', 'team-a', spec={}))
    reader = Reader({PODS_A: [*start, failure(), end]})
    inventory, _ = collect(monkeypatch, reader, {'workloads'}, namespaces=('team-a',))
    uids = tuple(result.properties['uid'] for result in inventory.of_kind('workloads', ('core/pods',)))
    assert uids == (('a', 'b') if later_page else ('b',))
    assert not [gap for gap in inventory.gaps if gap.operation == PODS_A]
    requests = [r for r in reader.calls if r.path == PODS_A]
    assert len(requests) == 2 + len(start) and requests[-1] == requests[-2]

    reader = Reader({PODS_A: [*start, failure(), failure(), failure()]})
    failed, _ = collect(monkeypatch, reader, {'workloads'}, namespaces=('team-a',))
    gap, = [gap for gap in failed.gaps if gap.operation == PODS_A]
    assert gap.reason == 'List' + reason
    assert len([r for r in reader.calls if r.path == PODS_A]) == 3 + len(start)


@pytest.mark.parametrize('failure', (
    *(ApiException(status=status) for status in (400, 401, 403, 404, 410)),
    SessionError('redirect_refused'), ssl.SSLError('synthetic bad TLS'),
))
def test_permanent_request_failures_are_never_retried(monkeypatch, backoff, failure):
    observed, count = perform(monkeypatch, '/version', [failure])
    assert observed.operation == '/version' and count == 1
    backoff.assert_not_awaited()


@pytest.mark.parametrize(('header', 'delay'), (
    ('2', 2), ('0', 0.25), ('8', None), ('-1', 0.25), ('Wed, 01 Jan 2030 00:00:00 GMT', 0.25), ('text', 0.25),
))
def test_retry_after_seconds_and_invalid_hints(monkeypatch, backoff, header, delay):
    failure = ApiException(status=429)
    failure.headers = {'Retry-After': header}
    observed, count = perform(monkeypatch, '/version', [failure, VERSION])
    if delay is None:
        assert observed.reason == 'VersionThrottled' and count == 1
        backoff.assert_not_awaited()
    else:
        assert observed.value == VERSION['gitVersion'] and count == 2
        backoff.assert_awaited_once_with(delay)


@pytest.mark.parametrize('status', (500, 502, 503, 504))
def test_all_approved_server_errors_are_transient(status):
    assert http_failure(status).code == 'server_unavailable'
    assert http_failure(501).code == 'request_failed'


def test_expiry_stops_retry_before_the_next_request(monkeypatch, backoff):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return current[0]

    current = [Clock(2030, 1, 1, tzinfo=timezone.utc)]
    expiry = current[0] + timedelta(seconds=1)
    monkeypatch.setattr('piarun.providers.kubernetes.auth.datetime', Clock)
    backoff.side_effect = lambda _: current.__setitem__(0, expiry)
    sdk = QueuedSdk('/version', [TimeoutError()])
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', lambda *_: sdk)

    async def run():
        auth = Credentials(AUTH.ca_pem, token=AUTH.token, expires_at=expiry)
        async with open_session(TARGET, auth) as session:
            return await server_version(session, CLUSTER)

    assert asyncio.run(run()).reason == 'VersionCredentialsExpired'
    assert paths(sdk.calls) == ['/version']
    sdk.close.assert_awaited_once()


def test_backoff_releases_slot_and_close_cancels_pending_read(monkeypatch, backoff):
    sdk = QueuedSdk('/version', [TimeoutError(), VERSION])
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', lambda *_: sdk)

    async def run():
        waiting = asyncio.Event()

        async def hold(_):
            waiting.set()
            await asyncio.Future()

        backoff.side_effect = hold
        async with open_session(TARGET, AUTH, parallel=1) as session:
            pending = asyncio.create_task(server_version(session, CLUSTER))
            await waiting.wait()
            assert (await asyncio.wait_for(server_version(session, CLUSTER), timeout=1)).value == VERSION['gitVersion']
            await session.aclose()
            with pytest.raises(asyncio.CancelledError):
                await pending

    asyncio.run(run())
    assert paths(sdk.calls) == ['/version', '/version']
    sdk.close.assert_awaited_once()


def test_scan_backoff_budget_is_shared_by_the_session(monkeypatch, backoff):
    failure = SessionError('throttled', retry_after=5)
    sdk = QueuedSdk('/version', [failure, failure, failure, failure])
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', lambda *_: sdk)

    async def run():
        async with open_session(TARGET, AUTH) as session:
            for _ in range(2):
                assert (await server_version(session, CLUSTER)).reason == 'VersionThrottled'

    asyncio.run(run())
    assert paths(sdk.calls) == ['/version'] * 4
    assert [call.args[0] for call in backoff.await_args_list] == [5, 5]
