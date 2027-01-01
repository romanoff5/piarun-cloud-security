"""Raw Kubernetes lists through the session, the filter and all rules, and the limits of the list client (PCI-10A.32)."""

import asyncio
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import aiohttp
import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, GapStatus, Inventory, Place
from piarun.providers.contract import Selection
from piarun.providers.kubernetes import list_reader
from piarun.providers.kubernetes.auth import Credentials, SessionError
from piarun.providers.kubernetes.capabilities import ApiResource, RESOURCE_SCOPES
from piarun.providers.kubernetes.projection import ListRequest
from piarun.providers.kubernetes.provider import KubernetesProvider
from piarun.providers.kubernetes.session import open_session
from tests.pci_10a_raw_lists import CLUSTER, MARK, metadata, namespaced, raw
from tests.test_pci_10a_auth_transport import pair  # noqa: F401 (fixture)
from tests.test_pci_10a_collection import sdk_for
from tests.test_pci_10a_discovery import AUTH, TARGET, SyntheticSdk, Wire
from tests.test_pci_10a_engine_integration import RULES, SERVICES


FIRST = '?limit=250'
LISTS = {path + FIRST: document for path, document in {**CLUSTER, **namespaced('team-a')}.items()}
PODS = '/api/v1/namespaces/team-a/pods'


class GuardedSdk(SyntheticSdk):
    """The synthetic client, with the same check before each request as the real one."""

    def __init__(self, responses, guard):
        super().__init__({path: reply for path, reply in responses.items() if not isinstance(reply, list)})
        self.queues = {path: list(reply) for path, reply in responses.items() if isinstance(reply, list)}
        self.guard = guard

    async def call_api(self, method, url, *, header_params):
        target = urlsplit(url)
        self.guard(method, target.path, target.query, headers=header_params, has_body=False)
        path = url.removeprefix(TARGET.origin)
        queued = self.queues.get(path)
        if queued:
            self.responses[path] = queued.pop(0)
        return await super().call_api(method, url, header_params=header_params)


def scan(monkeypatch, lists, services=SERVICES):
    """One scan with a metadata client and a list client, which share the synthetic cluster."""
    served, clients = {**sdk_for(monkeypatch).responses, **lists}, []

    def opened(_target, _material, _parallel, guard):
        clients.append(GuardedSdk(served, guard))
        return clients[-1]

    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', opened)
    monkeypatch.setattr('piarun.providers.kubernetes.request_retry.sleep', AsyncMock())

    async def run():
        async with open_session(TARGET, AUTH, parallel=4) as session:
            provider = KubernetesProvider(session, reader=session.filtered_lists())
            return Inventory.of([part async for part in provider.collect(Selection(frozenset(services)), 3)])

    inventory = asyncio.run(run())
    assert [client.close.await_count for client in clients] == [1, 1]
    return inventory, clients


def test_a_scan_of_raw_lists_gives_evidence_to_every_rule_and_keeps_no_marked_value(monkeypatch):
    inventory, (_, lists) = scan(monkeypatch, LISTS)
    assert not inventory.gaps and len(inventory.resources) == len(RESOURCE_SCOPES)
    assert sorted(path for _, path, _ in lists.calls) == sorted(LISTS)
    findings = AssessmentEngine().evaluate(Place('kubernetes', TARGET.account_id), inventory, RULES)
    assert len(findings) == 47 and all(finding.items for finding in findings)
    assert MARK in repr(LISTS) and MARK not in repr(inventory) and MARK not in repr(findings)
    status = {finding.rule_id: finding.status for finding in findings}
    assert {status[f'KSPM-{rule}'] for rule in ('WI-01', 'WI-03', 'WI-05', 'WI-13', 'WI-16')} == {FindingStatus.FLAGGED}
    assert status['KSPM-WH-01'] is FindingStatus.SECURE


def test_pages_follow_the_token_of_one_snapshot(monkeypatch):
    token = 'next+/=&'
    first = raw('Pod', {'metadata': metadata('one', 'team-a')}, continuation=token)
    second = raw('Pod', {'metadata': metadata('two', 'team-a')})
    following = f'{PODS}{FIRST}&continue=next%2B%2F%3D%26'
    inventory, (_, lists) = scan(monkeypatch, {**LISTS, PODS + FIRST: first, following: second}, {'workloads'})
    assert {'one', 'two'} <= {resource.ref.id for resource in inventory.resources} and not inventory.gaps
    queries = [parse_qs(urlsplit(path).query) for _, path, _ in lists.calls if urlsplit(path).path == PODS]
    assert queries == [{'limit': ['250']}, {'limit': ['250'], 'continue': [token]}]


@pytest.mark.parametrize(('reply', 'status', 'reason'), (
    (Wire({'message': MARK}, 403), GapStatus.DENIED, 'ListDenied'), (Wire({'message': MARK}, 410), GapStatus.FAILED, 'SnapshotExpired'),
    (Wire(MARK.encode()), GapStatus.FAILED, 'InvalidListPage'), (Wire({**raw('Pod'), 'kind': MARK}), GapStatus.FAILED, 'InvalidListPage'),
    (raw('Pod', {'metadata': {'name': MARK}}), GapStatus.PARTIAL, 'InvalidProjectedItem'),
))
def test_an_unusable_list_is_a_gap_and_the_others_stay(monkeypatch, reply, status, reason):
    inventory, _ = scan(monkeypatch, {**LISTS, PODS + FIRST: reply}, {'workloads'})
    gap, = inventory.gaps
    assert (gap.status, gap.reason, gap.operation) == (status, reason, PODS) and MARK not in repr(inventory)
    assert 'apps/deployments' in {resource.ref.kind for resource in inventory.resources}


def test_a_list_above_the_limit_is_a_gap(monkeypatch):
    monkeypatch.setattr(list_reader, '_MAX_LIST_BYTES', 200_000)
    inventory, _ = scan(monkeypatch, {**LISTS, PODS + FIRST: {**raw('Pod'), 'padding': 'x' * 300_000}}, {'workloads'})
    assert [(gap.status, gap.reason) for gap in inventory.gaps] == [(GapStatus.FAILED, 'ListPageTooLarge')]


def test_a_temporary_failure_is_repeated(monkeypatch):
    replies = [Wire({}, 503), LISTS[PODS + FIRST]]
    inventory, (_, lists) = scan(monkeypatch, {**LISTS, PODS + FIRST: replies}, {'workloads'})
    assert not inventory.gaps and [path for _, path, _ in lists.calls].count(PODS + FIRST) == 2


def opened_with_real_sdk(pair, monkeypatch, operate):  # noqa: F811
    connector = AsyncMock(side_effect=aiohttp.ClientConnectionError('synthetic'))
    monkeypatch.setattr(aiohttp.TCPConnector, 'connect', connector)

    async def run():
        async with open_session(TARGET, Credentials(pair[0].decode('ascii'), token='synthetic-key')) as session:
            with pytest.raises(SessionError) as caught:
                await operate(session, session.filtered_lists())
            return caught.value.code

    return asyncio.run(run()), connector


def test_only_the_filter_reaches_the_network_for_a_list(pair, monkeypatch):  # noqa: F811
    request = ListRequest(ApiResource('', 'pods'), 'team-a')

    async def through_the_filter(session, reader):
        await session.call(lambda _: reader.read_page(request))

    async def through_the_session(session, _):
        await session.call(lambda client: client.call_api('GET', TARGET.origin + PODS + FIRST))

    code, connector = opened_with_real_sdk(pair, monkeypatch, through_the_filter)
    assert code == 'connection_failed' and connector.await_count == 1
    code, connector = opened_with_real_sdk(pair, monkeypatch, through_the_session)
    assert code == 'operation_not_allowed' and connector.await_count == 0


@pytest.mark.parametrize('path', ('/version', '/api', '/apis/apps/v1', '/api/v1/pods', '/api/v1/namespaces/team-a/secrets', PODS + '/one',
                                  PODS + '/one/log', PODS + '?watch=true', '/api/v1/namespaces/team-a/configmaps'))
def test_the_list_client_reads_approved_collections_only(pair, monkeypatch, path):  # noqa: F811
    async def operate(session, reader):
        await session.call(lambda _: reader._client.call_api('GET', TARGET.origin + path))

    code, connector = opened_with_real_sdk(pair, monkeypatch, operate)
    assert code == 'operation_not_allowed' and connector.await_count == 0


def test_a_closed_session_gives_no_list_client(monkeypatch):
    sdk_for(monkeypatch)

    async def run():
        async with open_session(TARGET, AUTH) as session:
            pass
        with pytest.raises(SessionError) as caught:
            session.filtered_lists()
        assert caught.value.code == 'session_closed'

    asyncio.run(run())
