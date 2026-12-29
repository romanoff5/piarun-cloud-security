"""Synthetic projected inventory, versioned defaults and container scope boundaries."""

from dataclasses import replace

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import FindingStatus, Outcome
from piarun.rules.kubernetes.workload_profile import ImageOrigin
from piarun.rules.kubernetes.workloads import workload_rules
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_workloads import (
    ACCOUNT, CASES, DIGEST, IMAGE, PROFILE, assess, pod, subject, with_container,
)


def test_matrix_assigns_exactly_the_twenty_distinct_rule_ids():
    expected = {f'KSPM-{control}' for control, *_ in CASES}
    rules = workload_rules(PROFILE)
    actual = [rule.id for rule in rules]
    assert len(actual) == len(set(actual)) == len(expected) == 20
    assert set(actual) == expected
    assert all(rule.text.references and rule.text.remediation for rule in rules)


def test_engine_distinguishes_live_and_template_subjects_and_ignores_out_of_scope_kinds():
    risky = pod({'privileged': True})
    resources = [subject(risky, kind=kind) for kind in ('core/pods', 'apps/deployments', 'apps/statefulsets',
                                                      'apps/daemonsets', 'batch/jobs', 'batch/cronjobs', 'apps/replicasets')]
    finding = assess('WI-03', resources)
    checks = {(check.resource.kind, check.setting, check.key) for check in finding.flagged}
    assert checks == {
        ('core/pods', 'spec.containers', 'app'),
        ('apps/deployments', 'spec.template.spec.containers', 'app'),
        ('apps/statefulsets', 'spec.template.spec.containers', 'app'),
        ('apps/daemonsets', 'spec.template.spec.containers', 'app'),
        ('batch/jobs', 'spec.template.spec.containers', 'app'),
        ('batch/cronjobs', 'spec.jobTemplate.spec.template.spec.containers', 'app'),
    }
    assert {check.resource.within for check in finding.flagged} == {('namespaces', 'team-a')}


def test_projected_workload_pipeline_never_fills_absence_from_partial_pages(monkeypatch, caplog):
    marker = 'synthetic-prohibited-probe-target'
    declared = pod({'privileged': True})
    extra = with_container(hostOverrides=[{'hook': 'livenessProbe', 'field': 'httpGet.host', 'host': marker}])
    reader = Reader({
        NAMESPACES: [page(item('team-a', 'ns-a'))],
        PODS_A: [page(item('partial', 'partial-uid', 'team-a', spec=pod()), complete=False, continuation='next'),
                 page(item('complete', 'complete-uid', 'team-a', spec=declared),
                      item('extra', 'extra-uid', 'team-a', spec=extra))],
    })
    result, paths = collect(monkeypatch, reader, {'workloads', 'cluster'})
    rule, = [rule for rule in workload_rules(PROFILE) if rule.id == 'KSPM-WI-03']
    finding, = AssessmentEngine().evaluate(replace(ACCOUNT, account=reader.account_id), result, (rule,))
    assert set(paths) == {'/api', '/apis', '/version'}
    assert [(check.resource.id, check.outcome) for check in finding.items] == [
        ('complete', Outcome.INSECURE), ('partial', Outcome.UNKNOWN),
    ]
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert marker not in repr(result) and marker not in repr(finding) and marker not in caplog.text


def test_non_root_and_profiles_resolve_container_fields_before_pod_defaults():
    spec = pod({'runAsNonRoot': False, 'seccompProfile': {'type': 'Localhost', 'localhostProfile': 'approved.json'}},
               securityContext={'runAsNonRoot': True, 'seccompProfile': {'type': 'RuntimeDefault'}})
    profile = replace(PROFILE, seccomp_local=frozenset({'approved.json'}))
    assert assess('WI-02', [subject(spec)]).flagged[0].evidence.values['runAsNonRoot'] is False
    seccomp = assess('WI-09', [subject(spec)], profile=profile)
    assert seccomp.status is FindingStatus.SECURE and seccomp.items[0].evidence.values['scope'] == 'container'


def test_escalation_detects_sys_admin_despite_an_explicit_denial():
    spec = pod({'allowPrivilegeEscalation': False, 'capabilities': {'add': ['SYS_ADMIN']}})
    assert assess('WI-07', [subject(spec)]).status is FindingStatus.FLAGGED


@pytest.mark.parametrize('control', ['WI-10', 'WI-14', 'WI-16'])
def test_version_sensitive_decisions_require_an_observed_supported_server(control):
    spec = pod({'appArmorProfile': {'type': 'RuntimeDefault'}})
    for version in (None, 'v1.35.11', 'v1.38.0', 'unrecognized'):
        assert assess(control, [subject(spec)], version=version).status is FindingStatus.INCOMPLETE
    assert assess(control, [subject(spec)], version='v1.36.8-vendor').status is FindingStatus.SECURE


def test_versioned_sysctl_policy_accepts_newer_names_only_at_the_approved_minor():
    spec = pod(securityContext={'sysctls': [{'name': 'net.ipv4.tcp_notsent_lowat'}]})
    assert assess('WI-13', [subject(spec)]).status is FindingStatus.SECURE
    assert assess('WI-13', [subject(spec)], profile=replace(PROFILE, minor=36)).status is FindingStatus.FLAGGED


def test_probe_markers_never_copy_an_unrecognized_host_field():
    host = 'synthetic-host-value'
    spec = with_container(hostOverrides=[{'hook': 'startupProbe', 'field': host}])
    finding = assess('WI-16', [subject(spec)])
    assert finding.status is FindingStatus.INCOMPLETE and host not in repr(finding)


def test_resource_rules_distinguish_sidecars_finite_init_and_ephemeral_containers():
    spec = pod(
        containers=[], initContainers=[{'name': 'finite'}, {'name': 'sidecar', 'restartPolicy': 'Always'}],
        ephemeralContainers=[{'name': 'debug', 'image': {'repository': 'tools'}}],
    )
    requests = assess('WH-03', [subject(spec)])
    assert [(check.key, check.outcome) for check in requests.items] == [
        ('debug', Outcome.NOT_APPLICABLE), ('sidecar', Outcome.INSECURE), ('finite', Outcome.NOT_APPLICABLE),
    ]
    limits = assess('WH-04', [subject(spec)])
    assert {check.key for check in limits.flagged} == {'finite', 'sidecar'}
    images = assess('WH-01', [subject(spec)])
    assert images.flagged[0].key == 'debug'


@pytest.mark.parametrize('enabled, status', [(False, FindingStatus.FLAGGED), (None, FindingStatus.INCOMPLETE),
                                              (True, FindingStatus.SECURE)])
def test_pod_budget_substitutes_only_under_explicit_versioned_evaluation_policy(enabled, status):
    spec = pod(resources={'requests': {'cpu': '1e-1', 'memory': '128Mi'}, 'limits': {'memory': '1Gi'}})
    profile = replace(PROFILE, pod_budgets=enabled)
    for control in ('WH-03', 'WH-04'):
        assert assess(control, [subject(spec)], profile=profile).status is status
    if enabled:
        finding = assess('WH-03', [subject(spec)], profile=profile)
        assert finding.items[0].evidence.values['cpu']['scope'] == 'pod'
        assert assess('WH-03', [subject(spec)], profile=profile, version=None).status is FindingStatus.INCOMPLETE


def test_implicit_registry_qualification_and_exact_origin_ports():
    image = with_container(image={'repository': 'sample', 'digest': DIGEST})
    profile = replace(PROFILE, image_origins=(ImageOrigin('docker.io', 'library'),))
    assert assess('WH-02', [subject(image)], profile=profile).items[0].evidence.values['repository'] == 'library/sample'
    unknown = assess('WH-02', [subject(image)], profile=replace(profile, default_registry=None))
    assert unknown.status is FindingStatus.INCOMPLETE
    spec = with_container(image={**IMAGE, 'registry': 'approved.invalid:443'})
    assert assess('WH-02', [subject(spec)]).status is FindingStatus.FLAGGED


@pytest.mark.parametrize('origin', [ImageOrigin('bad'), ImageOrigin('UPPER.invalid'),
                                    ImageOrigin('approved.invalid', 'team//subtree')])
def test_invalid_image_policy_input_is_rejected_before_assessment(origin):
    with pytest.raises(ValueError, match='canonical registry and repository prefix'):
        workload_rules(replace(PROFILE, image_origins=(origin,)))
