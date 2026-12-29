"""Bounded SDK calls, cancellation and session cleanup under the offline guard."""

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, Mock

import pytest

from piarun.providers.kubernetes import session, transport
from piarun.providers.kubernetes.auth import ClusterTarget, Credentials, SessionError


TARGET = ClusterTarget('fixed-account', 'chosen-context', 'https://cluster.invalid')
CREDENTIALS = Credentials('-----BEGIN CERTIFICATE-----\nsynthetic', token='synthetic-token')


@pytest.fixture
def client(monkeypatch):
    client = Mock(close=AsyncMock())
    monkeypatch.setattr(transport, '_open_client', Mock(return_value=client))
    return client


def test_close_drains_inflight_and_prevents_queued_calls(client):
    async def run():
        entered, drained = asyncio.Event(), asyncio.Event()
        waiting = asyncio.Event()
        never_started = AsyncMock(side_effect=AssertionError('queued operation crossed closure'))

        async def running(_):
            entered.set()
            try:
                await asyncio.Future()
            finally:
                drained.set()

        async def queued(session):
            waiting.set()
            await session.call(never_started)

        async def close():
            assert drained.is_set()

        client.close.side_effect = close
        async with session.open_session(TARGET, CREDENTIALS, parallel=1) as opened:
            active = asyncio.create_task(opened.call(running))
            await entered.wait()
            queued_call = asyncio.create_task(queued(opened))
            await waiting.wait()
            await asyncio.gather(opened.aclose(), opened.aclose())
            results = await asyncio.gather(active, queued_call, return_exceptions=True)
            assert isinstance(results[0], asyncio.CancelledError)
            assert isinstance(results[1], SessionError) and results[1].code == 'session_closed'
        never_started.assert_not_awaited()

    asyncio.run(run())
    client.close.assert_awaited_once()


def test_owner_cancellation_drains_before_exit(client):
    async def run():
        entered, drained = asyncio.Event(), asyncio.Event()

        async def work(_):
            entered.set()
            try:
                await asyncio.Future()
            finally:
                drained.set()

        async def owner():
            async with session.open_session(TARGET, CREDENTIALS) as opened:
                await opened.call(work)

        task = asyncio.create_task(owner())
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert drained.is_set()

    asyncio.run(run())
    client.close.assert_awaited_once()


def test_timeout_cancels_operation_and_releases_budget(client):
    async def run():
        drained = asyncio.Event()

        async def work(_):
            try:
                await asyncio.Future()
            finally:
                drained.set()

        async with session.open_session(TARGET, CREDENTIALS, timeout=0.02) as opened:
            with pytest.raises(SessionError) as caught:
                await opened.call(work)
            assert caught.value.code == 'timed_out' and drained.is_set()
            assert await opened.call(AsyncMock(return_value='next')) == 'next'

    asyncio.run(run())
    client.close.assert_awaited_once()


def test_expiry_is_checked_before_each_operation(client, monkeypatch):
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    credentials = Credentials(CREDENTIALS.ca_pem, token=CREDENTIALS.token, expires_at=expiry)
    later = Mock(side_effect=SessionError('expired_credentials'))
    operation = AsyncMock()
    monkeypatch.setattr(session, 'check_expiry', later)

    async def run():
        async with session.open_session(TARGET, credentials) as opened:
            with pytest.raises(SessionError, match='declared expiration'):
                await opened.call(operation)

    asyncio.run(run())
    later.assert_called_once_with(expiry)
    operation.assert_not_awaited()


def test_scope_closes_client_when_body_fails(client):
    async def run():
        async with session.open_session(TARGET, CREDENTIALS):
            raise RuntimeError('synthetic body failure')

    with pytest.raises(RuntimeError, match='synthetic body failure'):
        asyncio.run(run())
    client.close.assert_awaited_once()
