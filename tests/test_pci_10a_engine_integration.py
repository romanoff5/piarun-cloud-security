"""Kubernetes projected evidence evaluated by the existing Piarun engine."""

from dataclasses import replace

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine import AssessmentEngine
from piarun.engine.evidence import EvidenceWalk
from piarun.model import GLOBAL, FindingStatus, GapStatus, Inventory, Outcome, Place, Results, Run
from piarun.providers.kubernetes.auth import SessionError
from piarun.rules.paths import ANY
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, PODS_B, Reader, collect, item, page
from tests.test_pci_10a_compatibility import controls, discovery


SERVICES = frozenset({'admission', 'cluster', 'identity', 'network', 'storage', 'workloads'})
RULES = controls('self-managed', 'upstream', 37)
RUN = Run('2026-12-29', '1', 'kspm-v1.1')
_VERSION = 'v1.37.4'
_ACCOUNT_A = f'{NAMESPACES}/team-a/serviceaccounts'
_POLICIES_A = '/apis/networking.k8s.io/v1/namespaces/team-a/networkpolicies'
_POLICIES_B = '/apis/networking.k8s.io/v1/namespaces/team-b/networkpolicies'
_SERVICE_A = f'{NAMESPACES}/team-a/services'


def _pods():
    return {
        PODS_A: [page(
            item('sample.app', 'pod-a', 'team-a', spec={
                'serviceAccountName': 'worker', 'containers': [
                    {'name': 'app', 'securityContext': {'runAsNonRoot': True, 'runAsUser': 101}},
                    {'name': 'helper', 'securityContext': {'runAsNonRoot': False, 'runAsUser': 0}},
                ],
            }),
            item('undecided', 'pod-unknown', 'team-a', spec={
                'os': {'name': 'unrecognized'}, 'automountServiceAccountToken': False, 'containers': [{'name': 'app'}],
            }),
        )],
        PODS_B: [page(item('sample.app', 'pod-b', 'team-b', spec={
            'os': {'name': 'windows'}, 'automountServiceAccountToken': False, 'containers': [{'name': 'app'}],
        }))],
    }


@pytest.fixture
def mixed_result(monkeypatch):
    reader = Reader({
        **_pods(),
        NAMESPACES: [page(item('team-a', 'ns-a'), item('team-b', 'ns-b'))],
        _ACCOUNT_A: [SessionError('denied')],
        _POLICIES_A: [SessionError('denied')],
        _POLICIES_B: [page(item('isolate', 'net-b', 'team-b', spec={'podSelector': {}, 'policyTypes': ['Ingress']}))],
        _SERVICE_A: [page(item('exposed', 'svc-a', 'team-a', spec={'type': 'NodePort'}))],
    })
    inventory, paths = collect(monkeypatch, reader, SERVICES, overrides=discovery('self-managed', _VERSION))
    assert set(paths) == {'/version', '/api', '/apis'}
    account = Place('kubernetes', reader.account_id)
    findings = AssessmentEngine().evaluate(account, inventory, tuple(reversed(RULES)))
    return Results(account, RUN, tuple(SERVICES), inventory, findings)


def test_engine_keeps_observed_items_and_all_four_counts(mixed_result):
    results = mixed_result
    finding = next(finding for finding in results.findings if finding.rule_id == 'KSPM-WI-02')
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.numbers == (4, 1, 0, 1, 1, 1)
    assert not results.is_complete
    expected = {
        ('team-a', 'sample.app', 'app', Outcome.SECURE, 'pod-a'),
        ('team-a', 'sample.app', 'helper', Outcome.INSECURE, 'pod-a'),
        ('team-a', 'undecided', 'app', Outcome.UNKNOWN, 'pod-unknown'),
        ('team-b', 'sample.app', 'app', Outcome.NOT_APPLICABLE, 'pod-b'),
    }
    assert {(check.resource.within[1], check.resource.id, check.key, check.outcome, check.evidence.values['uid'])
            for check in finding.items} == expected
    flagged, = finding.flagged
    assert flagged.evidence.values['runAsUser'] == 0
    assert flagged.evidence.values['runAsNonRoot'] is False
    assert flagged.evidence.values['apiVersion'] == 'v1'
    assert flagged.evidence.values['profile'] == 'workload-v1.2-kubernetes-1.37'
    assert flagged.evidence.source == 'core/pods:spec.containers'
    assert finding.text.remediation and finding.text.references
    saved = from_schema_1(to_schema_1(results)).results
    modern = {row.rule_id: row for row in saved.findings}
    restored = modern['KSPM-WI-02']
    assert restored.numbers == finding.numbers and restored.flagged == finding.flagged
    assert saved.inventory.gaps == results.inventory.gaps and not saved.is_complete
    assert modern['KSPM-NET-01'].flagged[0].resource.id == 'exposed'


def test_missing_dependencies_do_not_promote_workload_or_unrelated_service_results(mixed_result):
    results = mixed_result
    findings = {finding.rule_id: finding for finding in results.findings}
    assert {(gap.place.service, gap.operation, gap.status) for gap in results.inventory.gaps} == {
        ('identity', _ACCOUNT_A, GapStatus.DENIED), ('network', _POLICIES_A, GapStatus.DENIED),
    }
    mounts = findings['KSPM-ID-03']
    unknown, = mounts.with_outcome(Outcome.UNKNOWN)
    assert mounts.status is FindingStatus.INCOMPLETE and mounts.numbers == (3, 0, 0, 1, 2, 0)
    assert unknown.evidence.values['reason'] == 'ServiceAccountUnavailable'
    assert unknown.evidence.values['serviceAccountNamespace'] == 'team-a'
    policies = findings['KSPM-NET-03']
    assert policies.status is FindingStatus.INCOMPLETE and policies.numbers == (3, 0, 0, 2, 1, 0)
    secure, = policies.with_outcome(Outcome.SECURE)
    assert secure.resource.within == ('namespaces', 'team-b')
    assert findings['KSPM-NET-01'].status is FindingStatus.FLAGGED
    assert findings['KSPM-NET-01'].lacks_data
    assert findings['KSPM-CL-01'].status is FindingStatus.SECURE
    assert all(gap.place.covers(finding.service) for finding in findings.values() for gap in finding.gaps)


def test_inventory_path_walk_keeps_a_dotted_object_name_one_segment(mixed_result):
    walk = EvidenceWalk(mixed_result.inventory)
    app = ('workloads', 'namespaces', 'team-a', 'core/pods', 'sample.app', 'spec', 'containers')
    assert walk.objects((*app, ANY)) == ()
    (names, containers), = walk.objects(app)
    assert names == app
    assert [(container['name'], container['securityContext']['runAsUser']) for container in containers] == [
        ('app', 101), ('helper', 0),
    ]


def test_same_observations_and_rules_are_stable_across_submission_order(mixed_result):
    results = mixed_result
    inventory = results.inventory
    reverse = Inventory.of((*reversed(inventory.gaps), *reversed(inventory.settings), *reversed(inventory.resources)))
    assert results.findings == AssessmentEngine().evaluate(results.account, reverse, RULES)


@pytest.mark.parametrize('denied', (False, True), ids=('complete-empty', 'lists-denied'))
def test_complete_empty_collection_and_denied_collection(monkeypatch, denied):
    replies = {NAMESPACES: [SessionError('denied')]} if denied else {}
    reader = Reader(replies)
    inventory, _ = collect(monkeypatch, reader, SERVICES, overrides=discovery('self-managed', _VERSION))
    account = Place('kubernetes', reader.account_id)
    findings = AssessmentEngine().evaluate(account, inventory, RULES)
    assert len(findings) == len({row.rule_id for row in findings}) == 47
    workload = next(row for row in findings if row.rule_id == 'KSPM-WI-02')
    assert workload.status is (FindingStatus.INCOMPLETE if denied else FindingStatus.NOT_APPLICABLE)
    assert workload.numbers.checked == 0
    assert inventory.is_complete is not denied
    cluster = replace(account, service='cluster', region=GLOBAL)
    assert inventory.look_up(cluster, 'serverVersion').value == _VERSION
