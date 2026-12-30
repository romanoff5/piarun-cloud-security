"""Identity projection precedence and fail-closed synthetic collection."""

from dataclasses import replace

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Gap, GapStatus, Outcome, Results, Run
from piarun.rules.kubernetes.identity import identity_rules
from piarun.rules.kubernetes.identity_profile import MountApproval, ProjectionApproval, WorkloadIdentity
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_identity import ACCOUNT, IDENTITY, PROFILE, PROJECTION, account, assess, pod, projected


def test_pod_override_precedes_service_account_and_carries_only_configured_evidence():
    disabled = account(automountServiceAccountToken=False)
    enabled = account(automountServiceAccountToken=True)
    workload = pod({'automountServiceAccountToken': True, 'serviceAccountName': 'default'})
    evidence = assess('03', [workload, disabled], version=None).flagged[0].evidence.values
    assert evidence['effectiveAutomount'] is True and evidence['settingSource'] == 'podSpec'
    workload = pod({'automountServiceAccountToken': False, 'serviceAccountName': 'default'})
    assert assess('03', [workload, enabled], version=None).status is FindingStatus.SECURE
    inherited = pod({'serviceAccountName': 'default'})
    evidence = assess('03', [inherited, enabled], version=None).flagged[0].evidence.values
    assert evidence['serviceAccountUid'] == enabled.properties['uid'] and evidence['settingSource'] == 'serviceAccount'


def test_service_account_lookup_does_not_cross_namespace_or_treat_denial_as_absence():
    denied = Gap(IDENTITY, GapStatus.DENIED, 'ListDenied', '/api/v1/namespaces/team-a/serviceaccounts')
    wrong_scope = account('worker', 'team-b', automountServiceAccountToken=False)
    finding = assess('03', [pod({'serviceAccountName': 'worker'}), wrong_scope], gaps=(denied,))
    assert finding.status is FindingStatus.INCOMPLETE
    assert finding.items[0].evidence.values['reason'] == 'ServiceAccountUnavailable'
    assert finding.items[0].evidence.values['serviceAccountNamespace'] == 'team-a'


@pytest.mark.parametrize('version', (None, 'v1.35.8', 'v1.38.0', 'unverified'))
def test_implicit_automount_and_duration_require_observed_supported_version(version):
    workload = pod({'serviceAccountName': 'default'})
    expected = FindingStatus.FLAGGED if version in ('v1.35.8', 'v1.38.0') else FindingStatus.INCOMPLETE
    assert assess('03', [workload, account()], version=version).status is expected
    approval = ProjectionApproval(WorkloadIdentity('core/pods', 'team-a', 'widget'), 'api', 'api-server', 3600)
    profile = replace(PROFILE, tokens=replace(PROFILE.tokens, projections=frozenset({approval})))
    token = {'origin': 'explicit', 'audienceClass': 'api-server'}
    spec = {'volumes': [{'name': 'api', 'sourceType': 'projected', 'serviceAccountTokens': [token]}]}
    assert assess('06', [pod(spec)], profile=profile, version=version).status is FindingStatus.INCOMPLETE
    finding = assess('06', [pod(spec)], profile=profile, version='v1.36.8-vendor')
    assert finding.status is FindingStatus.SECURE
    assert finding.items[0].evidence.values['projections'][0]['effectiveRequestedSeconds'] == 3600


def test_workload_and_service_account_approval_is_scope_specific_for_cronjob_templates():
    approval = MountApproval(WorkloadIdentity('batch/cronjobs', 'team-a', 'nightly'), 'worker')
    profile = replace(PROFILE, tokens=replace(PROFILE.tokens, automatic=frozenset({approval})))
    spec = {'jobTemplate': {'spec': {'template': {'spec': {'serviceAccountName': 'worker'}}}}}
    job = projected('cronjobs', 'nightly', 'team-a', group='batch', spec=spec)
    credentials = account('worker')
    secure = assess('03', [job, credentials], profile=profile)
    assert secure.status is FindingStatus.SECURE
    assert secure.items[0].resource == job.ref
    unapproved = pod({'serviceAccountName': 'worker'}, name='nightly')
    assert assess('03', [unapproved, credentials], profile=profile).status is FindingStatus.FLAGGED


def test_projection_approval_restricts_audience_volume_and_duration():
    workload = WorkloadIdentity('core/pods', 'team-a', 'widget')
    approval = ProjectionApproval(workload, 'api', 'api-server', 1800)
    profile = replace(PROFILE, tokens=replace(PROFILE.tokens, projections=frozenset({approval})))
    assert assess('06', [pod(PROJECTION)], profile=profile).status is FindingStatus.SECURE
    base = {'origin': 'explicit', 'audienceClass': 'api-server', 'expirationSeconds': 1800}
    for realm, token in (('other', base), ('api', {**base, 'expirationSeconds': 1801}),
                         ('api', {**base, 'audienceClass': 'unapproved'})):
        workload = pod({'volumes': [{'name': realm, 'sourceType': 'projected', 'serviceAccountTokens': [token]}]})
        evidence = assess('06', [workload], profile=profile).flagged[0].evidence.values
        assert evidence['violations'][0]['volume'] == realm
        assert evidence['violations'][0]['audienceClass'] == token['audienceClass']


def test_pod_volume_name_cannot_establish_token_projection_origin():
    token = {'audienceClass': 'api-server', 'expirationSeconds': 1800}
    volume = {'name': 'kube-api-access-example', 'sourceType': 'projected'}
    unverified = pod({'volumes': [{**volume, 'serviceAccountTokens': [token]}]})
    unknown = assess('06', [unverified])
    assert unknown.status is FindingStatus.INCOMPLETE
    assert unknown.items[0].evidence.values['unresolved'] == ('ProjectionOriginUnverified',)
    declared = pod({'volumes': [{**volume, 'serviceAccountTokens': [{**token, 'origin': 'explicit'}]}]})
    result = assess('06', [declared])
    assert result.status is FindingStatus.FLAGGED
    assert result.flagged[0].evidence.values['violations'][0]['origin'] == 'explicit'
    automatic = pod({'volumes': [{**volume, 'serviceAccountTokens': [{**token, 'origin': 'automatic'}]}]})
    result = assess('06', [automatic])
    assert result.status is FindingStatus.SECURE
    assert 'requestedSeconds' not in result.items[0].evidence.values['projections'][0]


def test_controller_template_projection_is_an_explicit_declaration():
    volume = {'name': 'access', 'sourceType': 'projected', 'serviceAccountTokens': [{'audienceClass': 'api-server'}]}
    controller = projected('deployments', 'widget', 'team-a', group='apps',
                           spec={'template': {'spec': {'volumes': [volume]}}})
    assert assess('06', [controller]).status is FindingStatus.FLAGGED


def test_partial_projected_collection_preserves_finding_and_drops_token_content(monkeypatch, caplog):
    marker = 'synthetic-forbidden-token-value'
    unknown_origin = 'synthetic-unclassified-origin-text'
    sa_path = f'{NAMESPACES}/team-a/serviceaccounts'
    resource = item('widget', 'uid-widget', 'team-a', spec=PROJECTION)
    invalid = {'volumes': [{'name': 'api', 'sourceType': 'projected', 'serviceAccountTokens': [{'token': marker}]}]}
    invalid_origin = {'volumes': [{'name': 'api', 'sourceType': 'projected',
                                  'serviceAccountTokens': [{'origin': unknown_origin}]}]}
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'))],
        PODS_A: [page(resource, item('rejected', 'uid-rejected', 'team-a', spec=invalid),
                      item('invalid-origin', 'uid-invalid-origin', 'team-a', spec=invalid_origin))],
        sa_path: [page(item('default', 'uid-default', 'team-a'), complete=False)],
    })
    inventory, paths = collect(monkeypatch, reader, {'identity', 'workloads', 'cluster'})
    rules = [rule for rule in identity_rules(PROFILE) if rule.id in ('KSPM-ID-03', 'KSPM-ID-06')]
    target = replace(ACCOUNT, account=reader.account_id)
    findings = AssessmentEngine().evaluate(target, inventory, rules)
    automatic, explicit = findings
    assert set(paths) == {'/api', '/apis', '/version'}
    assert not any('/secrets' in request.path or request.path.endswith('/token') for request in reader.calls)
    assert automatic.items[0].outcome is Outcome.UNKNOWN
    assert automatic.items[0].evidence.values['reason'] == 'IncompleteServiceAccountProjection'
    assert explicit.status is FindingStatus.FLAGGED and explicit.lacks_data
    assert explicit.flagged[0].resource.id == 'widget'
    results = Results(target, Run('2026-12-29', '1', 'identity'), ('identity', 'workloads', 'cluster'), inventory, findings)
    payload = to_schema_1(results)
    restored = from_schema_1(payload).results
    assert not restored.is_complete and restored.findings[1].flagged[0].resource == explicit.flagged[0].resource
    assert restored.findings[1].flagged[0].evidence.values['violations'][0]['requestedSeconds'] == 1800
    assert all(marker not in repr(evidence) for evidence in (inventory, payload, caplog.text))
    assert all(unknown_origin not in repr(evidence) for evidence in (inventory, payload, caplog.text))
