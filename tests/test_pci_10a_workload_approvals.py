"""Independent exact-scope workload approval and projected owner tests."""

from dataclasses import replace

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Gap, GapStatus, Inventory, Outcome, Setting
from piarun.rules.kubernetes.identity_profile import WorkloadIdentity
from piarun.rules.kubernetes.workload_profile import WorkloadApproval
from piarun.rules.kubernetes.workloads import workload_rules
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_workloads import ACCOUNT, PROFILE, WORKLOADS, assess, container, pod, subject


_HOST_PROCESS = {'windowsOptions': {'hostProcess': True}}
_CASES = (
    ('WI-01', pod(hostNetwork=True), 'hostNetwork'),
    ('WI-03', pod({'privileged': True}), 'app'),
    ('WI-04', pod(_HOST_PROCESS, os='windows'), 'app'),
    ('WI-05', pod(volumes=[{'name': 'config', 'sourceType': 'hostPath'}]), 'config'),
    ('WI-11', pod({'readOnlyRootFilesystem': False}), 'app'),
)


def approved(control, target, member):
    return WorkloadApproval(f'KSPM-{control}', target, member)


@pytest.mark.parametrize(('control', 'spec', 'member'), _CASES)
def test_approval_names_exact_workload_and_setting(control, spec, member):
    workload = subject(spec, kind='apps/daemonsets')
    exact = WorkloadIdentity(workload.ref.kind, 'team-a', workload.ref.id)
    grant = approved(control, exact, member)
    profile = replace(PROFILE, approvals=frozenset({grant}))
    result = assess(control, [workload], profile=profile)
    assert result.status is FindingStatus.SECURE
    granted, = [item for item in result.items if 'approvals' in item.evidence.values]
    assert granted.evidence.values['approvals'][0]['member'] == member
    assert assess(control, [workload]).status is FindingStatus.FLAGGED
    for different in (replace(exact, kind='apps/statefulsets'), replace(exact, namespace='team-b'),
                      replace(exact, name='another')):
        other = replace(profile, approvals=frozenset({replace(grant, workload=different)}))
        assert assess(control, [workload], profile=other).status is FindingStatus.FLAGGED
    wrong_member = 'hostPID' if control == 'WI-01' else 'another'
    other = replace(profile, approvals=frozenset({replace(grant, member=wrong_member)}))
    assert assess(control, [workload], profile=other).status is FindingStatus.FLAGGED


def test_approvals_do_not_cover_other_host_flags_or_containers():
    workload = WorkloadIdentity('core/pods', 'team-a', 'sample.workload')
    profile = replace(PROFILE, approvals=frozenset({approved('WI-01', workload, 'hostNetwork'),
                                                   approved('WI-03', workload, 'app')}))
    host = subject(pod(hostNetwork=True, hostPID=True))
    finding = assess('WI-01', [host], profile=profile)
    assert finding.status is FindingStatus.FLAGGED
    assert finding.flagged[0].evidence.values['approvals'][0]['member'] == 'hostNetwork'
    app = container({'privileged': True})
    new = subject(pod(containers=[app, {**app, 'name': 'sidecar'}]))
    assert [item.key for item in assess('WI-03', [new], profile=profile).flagged] == ['sidecar']


def owned_pod(spec, kind='DaemonSet', version='apps/v1', uid='controller-uid', controlling=True):
    observed = subject(spec, name='generated')
    owner = {'kind': kind, 'apiVersion': version, 'name': 'owner', 'uid': uid, 'controller': controlling}
    return replace(observed, properties={**observed.properties, 'ownerReference': owner})


def controller(spec, kind='apps/daemonsets'):
    observed = subject(spec, name='owner', kind=kind)
    return replace(observed, properties={**observed.properties, 'uid': 'controller-uid'})


def evaluate(control, workload, observed_controller, member, list_state=True):
    kind = observed_controller.ref.kind if observed_controller is not None else 'apps/daemonsets'
    profile = replace(PROFILE, approvals=frozenset({approved(control, WorkloadIdentity(kind, 'team-a', 'owner'), member)}))
    rules = [rule for rule in workload_rules(profile) if rule.id == f'KSPM-{control}']
    resources = (workload, observed_controller) if observed_controller is not None else (workload,)
    setting = Setting(WORKLOADS, ('workloadControllerLists', 'team-a', kind.split('/')[1]), True)
    operation = f'/apis/apps/v1/namespaces/team-a/{kind.split("/")[1]}'
    uncertain = Gap(WORKLOADS, GapStatus.PARTIAL, 'IncompleteProjection', operation)
    stream = (*resources, *((setting,) if list_state is not False else ()), *((uncertain,) if list_state is None else ()))
    finding, = AssessmentEngine().evaluate(ACCOUNT, Inventory.of(stream), rules)
    return next(item for item in finding.items if item.resource == workload.ref and (not item.key or item.key == member)
                and (control != 'WI-04' or item.key == member))


@pytest.mark.parametrize(('control', 'spec', 'member'), _CASES)
def test_controller_approval_requires_corresponding_template_setting(control, spec, member):
    workload = owned_pod(spec)
    checked = evaluate(control, workload, controller(spec), member)
    assert checked.outcome is Outcome.SECURE
    evidence = checked.evidence.values['approvals'][0]
    assert evidence['controllerUid'] == 'controller-uid' and evidence['originVerified'] is False
    safe = pod({'readOnlyRootFilesystem': True}, os='windows' if control == 'WI-04' else None)
    assert evaluate(control, workload, controller(safe), member).outcome is Outcome.INSECURE


@pytest.mark.parametrize(('kind', 'api_version', 'resource'), (
    ('DaemonSet', 'apps/v1', 'apps/daemonsets'), ('StatefulSet', 'apps/v1', 'apps/statefulsets'),
    ('Job', 'batch/v1', 'batch/jobs'),
))
def test_supported_direct_controllers(kind, api_version, resource):
    spec = pod({'privileged': True})
    workload = owned_pod(spec, kind, api_version)
    assert evaluate('WI-03', workload, controller(spec, resource), 'app').outcome is Outcome.SECURE


def test_mismatched_or_incomplete_owner_evidence_cannot_approve_pod():
    spec = pod({'privileged': True})
    observed = controller(spec)
    for workload, template, visibility in (
        (owned_pod(spec, uid='wrong'), observed, True), (owned_pod(spec), None, True),
        (owned_pod(spec, controlling=False), observed, True), (owned_pod(spec), observed, False),
        (owned_pod(spec), observed, None), (owned_pod(spec, kind='ReplicaSet'), observed, True),
        (owned_pod(spec), controller(pod(containers=[{'name': 'different', 'securityContext': {'privileged': True}}])), True),
    ):
        assert evaluate('WI-03', workload, template, 'app', visibility).outcome is Outcome.INSECURE


def test_writable_root_requires_an_explicit_matching_template_declaration_for_inheritance():
    workload = owned_pod(pod({'readOnlyRootFilesystem': False}))
    assert evaluate('WI-11', workload, controller(pod()), 'app').outcome is Outcome.INSECURE


def test_pod_host_process_needs_approval_for_every_affected_container():
    identity = WorkloadIdentity('core/pods', 'team-a', 'sample.workload')
    policy = replace(PROFILE, approvals=frozenset({approved('WI-04', identity, 'app')}))
    windows = pod(os='windows', securityContext=_HOST_PROCESS)
    assert assess('WI-04', [subject(windows)], profile=policy).status is FindingStatus.SECURE
    windows['containers'].append({'name': 'additional'})
    finding = assess('WI-04', [subject(windows)], profile=policy)
    assert {item.key for item in finding.flagged} == {'', 'additional'}


def test_verified_controller_list_and_owner_details_cross_projection(monkeypatch):
    path = '/apis/apps/v1/namespaces/team-a/daemonsets'
    pod_record = item('generated', 'pod-uid', 'team-a', spec={'hostNetwork': True})
    owner = {'apiVersion': 'apps/v1', 'kind': 'DaemonSet', 'name': 'owner', 'uid': 'controller-uid', 'controller': True}
    pod_record['metadata']['ownerReference'] = owner
    template = item('owner', 'controller-uid', 'team-a', spec={'template': {'spec': {'hostNetwork': True}}})
    reader = Reader({NAMESPACES: [page(item('team-a', 'namespace-uid'))], PODS_A: [page(pod_record)], path: [page(template)]})
    inventory, _ = collect(monkeypatch, reader, {'workloads'})
    workload, = tuple(inventory.of_kind('workloads', ('core/pods',)))
    assert workload.properties['ownerReference'] == owner
    assert inventory.look_up(workload.ref.place, 'workloadControllerLists', 'team-a', 'daemonsets').value is True
