"""Count attempts below the pinned SDK at a mocked aiohttp connector."""

import asyncio
from unittest.mock import AsyncMock

import aiohttp
import pytest

from piarun.model import GLOBAL, Place
from piarun.providers.kubernetes.cluster_version import server_version
from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_auth_transport import CANARY, TARGET, pair, token_credentials


@pytest.mark.parametrize('failure', (aiohttp.ClientOSError(10054, CANARY), aiohttp.ServerDisconnectedError(CANARY)))
def test_aiohttp_connection_replays_do_not_exceed_the_scan_budget(monkeypatch, pair, failure):
    transport_attempt = AsyncMock(side_effect=failure)
    wait = AsyncMock()
    monkeypatch.setattr(aiohttp.TCPConnector, 'connect', transport_attempt)
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.sleep', wait)

    async def run():
        async with open_session(TARGET, token_credentials(pair)) as session:
            place = Place('kubernetes', TARGET.account_id, 'cluster', GLOBAL)
            return await server_version(session, place)

    gap = asyncio.run(run())
    assert gap.reason == 'VersionConnectionFailed'
    assert transport_attempt.await_count == 3 and wait.await_count == 2
    assert CANARY not in repr(gap)
