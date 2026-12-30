"""The owner's decision of 2026-12-30: a workload without a declared operating system is assessed (PCI-10A.17)."""

from dataclasses import replace

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Inventory, Outcome, Results, Setting
from piarun.rules.kubernetes.workloads import workload_rules
from tests.test_pci_10a_engine_integration import RUN
from tests.test_pci_10a_workloads import ACCOUNT, CLUSTER, PROFILE, assess, container, pod, subject


LINUX = ('WI-02', 'WI-03', 'WI-07', 'WI-08', 'WI-09', 'WI-10', 'WI-11', 'WI-12', 'WI-13', 'WI-14', 'WI-15')
CONTROLS = (*LINUX, 'WI-04')
_RUNTIME = {'type': 'RuntimeDefault'}
_UNCONFINED = {'type': 'Unconfined'}
COMPLIANT = {
    'runAsNonRoot': True, 'runAsUser': 101, 'runAsGroup': 101, 'privileged': False, 'allowPrivilegeEscalation': False,
    'capabilities': {'drop': ['ALL']}, 'seccompProfile': _RUNTIME, 'appArmorProfile': _RUNTIME,
    'readOnlyRootFilesystem': True, 'procMount': 'Default', 'seLinuxOptions': {'type': 'container_t'},
    'windowsOptions': {'hostProcess': False},
}
VIOLATING = {
    'runAsNonRoot': False, 'runAsUser': 0, 'runAsGroup': 0, 'privileged': True, 'allowPrivilegeEscalation': True,
    'capabilities': {'add': ['NET_ADMIN']}, 'seccompProfile': _UNCONFINED, 'appArmorProfile': _UNCONFINED,
    'readOnlyRootFilesystem': False, 'procMount': 'Unmasked', 'seLinuxOptions': {'userSet': True},
    'windowsOptions': {'hostProcess': True},
}
_SYSCTL = {'sysctls': [{'name': 'net.ipv4.ip_forward'}]}
SECURE_POD = pod(COMPLIANT)
INSECURE_POD = pod(VIOLATING, securityContext=_SYSCTL)
# One setting of the compliant Pod changes. Privileged mode also overrides a denied privilege escalation.
SINGLE_CHANGES = (
    ('runAsUser', {'WI-02'}), ('privileged', {'WI-03', 'WI-07'}), ('windowsOptions', {'WI-04'}),
    ('allowPrivilegeEscalation', {'WI-07'}), ('capabilities', {'WI-08'}), ('seccompProfile', {'WI-09'}),
    ('appArmorProfile', {'WI-10'}), ('readOnlyRootFilesystem', {'WI-11'}), ('runAsGroup', {'WI-12'}),
    ('procMount', {'WI-14'}), ('seLinuxOptions', {'WI-15'}),
)


def statuses(spec, *, minor=37):
    """All workload rules in one run, as a scan does it. Only the twelve controls with an OS scope are returned."""
    server = Setting(CLUSTER, ('serverVersion',), f'v1.{minor}.4')
    rules = workload_rules(replace(PROFILE, minor=minor))
    findings = AssessmentEngine().evaluate(ACCOUNT, Inventory((subject(spec),), (), (server,)), rules)
    found = {finding.rule_id.removeprefix('KSPM-'): finding.status for finding in findings}
    return {control: found[control] for control in CONTROLS}


def test_the_shared_fixture_declares_no_operating_system():
    assert 'os' not in SECURE_POD and 'os' not in INSECURE_POD


@pytest.mark.parametrize('minor', (36, 37))
def test_undeclared_os_is_assessed_by_all_twelve_controls(minor):
    assert statuses(INSECURE_POD, minor=minor) == dict.fromkeys(CONTROLS, FindingStatus.FLAGGED)
    assert statuses(SECURE_POD, minor=minor) == dict.fromkeys(CONTROLS, FindingStatus.SECURE)


@pytest.mark.parametrize(('setting', 'flagged'), SINGLE_CHANGES, ids=[row[0] for row in SINGLE_CHANGES])
def test_one_violating_setting_flags_only_its_own_controls(setting, flagged):
    result = statuses(pod({**COMPLIANT, setting: VIOLATING[setting]}))
    assert {control for control, status in result.items() if status is FindingStatus.FLAGGED} == flagged
    assert {status for control, status in result.items() if control not in flagged} == {FindingStatus.SECURE}


def test_a_violating_sysctl_flags_only_its_own_control():
    result = statuses(pod(COMPLIANT, securityContext=_SYSCTL))
    assert result == {**dict.fromkeys(CONTROLS, FindingStatus.SECURE), 'WI-13': FindingStatus.FLAGGED}


@pytest.mark.parametrize(('spec', 'status'), ((INSECURE_POD, FindingStatus.FLAGGED), (SECURE_POD, FindingStatus.SECURE)),
                         ids=('violating', 'compliant'))
def test_declared_os_keeps_its_results(spec, status):
    outside = FindingStatus.NOT_APPLICABLE
    assert statuses({**spec, 'os': {'name': 'linux'}}) == {**dict.fromkeys(LINUX, status), 'WI-04': outside}
    assert statuses({**spec, 'os': {'name': 'windows'}}) == {**dict.fromkeys(LINUX, outside), 'WI-04': status}


@pytest.mark.parametrize('declared', ({}, {'name': 7}, {'name': None}, {'name': ''}, {'name': 'Linux'}, {'name': 'plan9'},
                                      'linux', None), ids=repr)
def test_malformed_or_unknown_os_stays_unknown(declared):
    assert statuses({**INSECURE_POD, 'os': declared}) == dict.fromkeys(CONTROLS, FindingStatus.INCOMPLETE)


@pytest.mark.parametrize('control', CONTROLS)
def test_incomplete_projection_never_counts_as_an_undeclared_os(control):
    observed = subject(INSECURE_POD)
    partial = replace(observed, properties={**observed.properties, 'projectionComplete': False})
    finding = assess(control, [partial])
    assert finding.status is FindingStatus.INCOMPLETE
    assert finding.items[0].evidence.values['reason'] == 'IncompleteWorkloadProjection'


@pytest.mark.parametrize('control', CONTROLS)
@pytest.mark.parametrize('kind', ('core/pods', 'apps/deployments', 'apps/statefulsets', 'apps/daemonsets', 'batch/jobs',
                                  'batch/cronjobs'))
def test_every_subject_and_container_type_is_covered(control, kind):
    groups = {'containers': 'app', 'initContainers': 'setup', 'ephemeralContainers': 'debug'}
    spec = pod(securityContext=_SYSCTL, **{group: [{**container(VIOLATING), 'name': name}] for group, name in groups.items()})
    finding = assess(control, [subject(spec, kind=kind)])
    named = {(check.setting.rsplit('.', 1)[-1], check.key) for check in finding.flagged}
    assert named == ({('spec', '')} if control == 'WI-13' else set(groups.items()))
    assert {check.resource.kind for check in finding.flagged} == {kind}


@pytest.mark.parametrize('control', CONTROLS)
def test_evidence_distinguishes_an_undeclared_from_a_declared_os(control):
    declared = 'windows' if control == 'WI-04' else 'linux'
    for spec, outcome in ((SECURE_POD, Outcome.SECURE), (INSECURE_POD, Outcome.INSECURE)):
        for os, expected in (({}, 'NotDeclared'), ({'os': {'name': declared}}, declared)):
            checks = assess(control, [subject({**spec, **os})]).with_outcome(outcome)
            assert checks and {check.evidence.values['os'] for check in checks} == {expected}


def test_undecided_setting_of_an_undeclared_os_says_so_and_names_the_policy_revision():
    check, = assess('WI-09', [subject(pod({'seccompProfile': {'type': 7}}))]).items
    assert check.outcome is Outcome.UNKNOWN and check.evidence.values['reason'] == 'InvalidProjectedField'
    assert check.evidence.values['os'] == 'NotDeclared'
    assert check.evidence.values['profile'] == 'workload-v1.2-kubernetes-1.37'


def test_a_saved_report_still_says_that_the_os_was_not_declared():
    finding = assess('WI-03', [subject(INSECURE_POD)])
    results = Results(ACCOUNT, RUN, ('workloads',), Inventory((subject(INSECURE_POD),), (), ()), (finding,))
    saved, = from_schema_1(to_schema_1(results)).results.findings
    assert saved.flagged[0].evidence.values['os'] == 'NotDeclared'
