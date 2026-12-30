"""Offline collection safety, evidence validation and cancellation contracts."""

import asyncio
from contextlib import aclosing

import pytest

from piarun.model import Gap, GapStatus, Resource, Setting
from piarun.providers.contract import Selection
from piarun.providers.kubernetes.auth import SessionError
from piarun.providers.kubernetes.provider import KubernetesProvider
from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_collection import AUTH, NAMESPACES, NODES, PODS_A, TARGET, Reader, collect, item, page, sdk_for


def test_missing_projection_does_not_request_discovery_or_raw_resources(monkeypatch):
    result, paths = collect(monkeypatch, None, {'cluster', 'workloads', 'typo'})
    assert paths == ['/version']
    assert not result.resources and len(result.settings) == 1
    assert {(g.place.service, g.status, g.reason) for g in result.gaps} == {
        ('cluster', GapStatus.UNSUPPORTED, 'ProjectionUnavailable'),
        ('workloads', GapStatus.UNSUPPORTED, 'ProjectionUnavailable'),
        ('typo', GapStatus.UNSUPPORTED, 'UnknownService'),
    }


def test_invalid_projection_does_not_leak_to_inventory_or_logs(monkeypatch, caplog):
    sensitive = 'synthetic-prohibited-literal'
    annotations = item('annotated', 'b', 'team-a')
    annotations['metadata']['annotations'] = {'custom': sensitive}
    raw_pod = item('raw', 'c', 'team-a', spec={'containers': [{'name': 'c', 'env': [{'value': sensitive}]}]})
    wrong_namespace = item('misrouted', 'd', 'team-b')
    wrong_version = item('unsupported', 'e', 'team-a', apiVersion='v1beta1')
    empty_identity = item('', '', 'team-a')
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'))],
        PODS_A: [page(annotations, raw_pod, wrong_namespace, wrong_version, empty_identity,
                      item('accepted', 'a', 'team-a'))],
    })
    result, paths = collect(monkeypatch, reader, {'workloads'})
    assert paths == ['/api', '/apis']
    assert [r.ref.id for r in result.resources] == ['accepted']
    assert [g.reason for g in result.gaps] == ['InvalidProjectedItem']
    assert sensitive not in repr(result) and sensitive not in caplog.text


def test_discovery_denial_blocks_list_and_preserves_version(monkeypatch):
    reader = Reader({})
    result, paths = collect(monkeypatch, reader, {'cluster'}, overrides={'/api': SessionError('denied')})
    assert paths == ['/version', '/api']
    assert not reader.calls and not result.resources and len(result.settings) == 1
    assert [(g.status, g.reason, g.operation) for g in result.gaps] == [(GapStatus.DENIED, 'DiscoveryDenied', NODES)]


def test_cluster_role_projection_keeps_aggregate_selectors_without_arbitrary_labels(monkeypatch):
    path = '/apis/rbac.authorization.k8s.io/v1/clusterroles'
    canary = 'synthetic-unrelated-label'
    extra = item('extra', 'uid-extra')
    extra['metadata']['labels'] = {'custom': canary}
    selector = {'clusterRoleSelectors': [{'matchLabels': {'example.org/bundle': 'reader'}}]}
    reader = Reader({path: [page(extra, item('accepted', 'uid-approved', aggregationRule=selector))]})
    result, _ = collect(monkeypatch, reader, {'identity'})
    role, = result.resources
    assert role.ref.id == 'accepted' and role.tags is None
    assert role.properties['aggregationRule']['clusterRoleSelectors'][0]['matchLabels'] == {'example.org/bundle': 'reader'}
    assert canary not in repr(result) and 'InvalidProjectedItem' in {gap.reason for gap in result.gaps}


@pytest.mark.parametrize(('value', 'status', 'reason'), [
    (b'{"gitVersion":"v1.37.1","gitVersion":"v1.37.4"}', GapStatus.FAILED, 'InvalidServerVersion'),
    ({'gitVersion': 'unrecognized'}, GapStatus.FAILED, 'InvalidServerVersion'),
    (SessionError('denied'), GapStatus.DENIED, 'VersionDenied'),
])
def test_invalid_or_denied_version_does_not_remove_node_evidence(monkeypatch, value, status, reason):
    result, _ = collect(monkeypatch, Reader({NODES: [page(item('node', 'a'))]}), {'cluster'},
                        overrides={'/version': value})
    observed, = result.resources
    assert observed.ref.id == 'node'
    assert result.settings == (Setting(observed.ref.place, ('verifiedLists', 'nodes'), True),)
    assert [(g.status, g.reason, g.operation) for g in result.gaps] == [(status, reason, '/version')]


def test_page_safety_budget_is_visible_and_keeps_received_items(monkeypatch):
    monkeypatch.setattr('piarun.providers.kubernetes.pages._MAX_PAGES', 1)
    reader = Reader({NODES: [page(item('node', 'a'), continuation='has-more')]})
    result, _ = collect(monkeypatch, reader, {'cluster'})
    assert [r.ref.id for r in result.resources] == ['node']
    assert [g.reason for g in result.gaps] == ['PageBudgetExceeded']


def test_projection_page_larger_than_requested_limit_is_not_truncated(monkeypatch):
    items = tuple(item(f'node-{i}', f'uid-{i}') for i in range(251))
    result, _ = collect(monkeypatch, Reader({NODES: [page(*items)]}), {'cluster'})
    assert result.is_complete and len(result.resources) == 251


def test_wrong_cluster_or_namespace_rejected_before_io(monkeypatch):
    sdk = sdk_for(monkeypatch)
    reader = Reader({})

    async def run():
        async with open_session(TARGET, AUTH) as session:
            reader.account_id = 'another-cluster'
            with pytest.raises(ValueError, match='does not match'):
                KubernetesProvider(session, reader=reader)
            reader.account_id = TARGET.account_id
            reader.origin = 'https://other.invalid'
            with pytest.raises(ValueError, match='does not match'):
                KubernetesProvider(session, reader=reader)
            reader.origin = TARGET.origin
            with pytest.raises(SessionError) as error:
                KubernetesProvider(session, reader=reader, namespaces=('bad/path',))
            assert error.value.code == 'operation_not_allowed'

    asyncio.run(run())
    assert not reader.calls and not sdk.calls


class BlockingReader(Reader):
    def __init__(self):
        super().__init__({})
        self.started = asyncio.Event()
        self.finished = []
        self.active = set()

    async def read_page(self, request):
        if request.path == PODS_A:
            await self.started.wait()
            return page(item('pod', 'a', 'team-a'))
        self.active.add(request.path)
        self.started.set()
        try:
            await asyncio.Event().wait()
        finally:
            self.active.remove(request.path)
            self.finished.append(request.path)


@pytest.mark.parametrize('cancel', [True, False])
def test_cancel_or_early_close_drains_bounded_requests_and_preserves_observations(monkeypatch, cancel):
    sdk = sdk_for(monkeypatch)

    async def run():
        reader = BlockingReader()
        async with open_session(TARGET, AUTH, parallel=4) as session:
            provider = KubernetesProvider(session, reader=reader, namespaces=('team-a',))
            async with aclosing(provider.collect(Selection(frozenset({'workloads'})), 2)) as stream:
                assert isinstance(await anext(stream), Gap)
                assert isinstance(await asyncio.wait_for(anext(stream), 1), Resource)
                assert len(reader.active) == 1
                if cancel:
                    pending = asyncio.create_task(anext(stream))
                    await asyncio.sleep(0)
                    pending.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await pending
            assert not reader.active and reader.finished
            sdk.close.assert_not_awaited()
        sdk.close.assert_awaited_once()

    asyncio.run(run())
