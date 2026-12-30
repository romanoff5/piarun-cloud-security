"""Stable Kubernetes engine subjects and the existing exception boundary."""

from dataclasses import replace

import pytest

from piarun.contracts import from_schema_1, to_schema_1
from piarun.engine import AssessmentEngine, accept, path_of
from piarun.model import FindingStatus, Inventory, Outcome, Results
from tests.test_pci_10a_engine_integration import RULES, RUN
from tests.test_pci_10a_workloads import ACCOUNT, container, pod, subject


_HOST = 'KSPM-WI-01'
_USER = 'KSPM-WI-02'


def _assess(rule_id, *resources):
    inventory = Inventory.of(resources)
    rule, = (rule for rule in RULES if rule.id == rule_id)
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, [rule])
    return finding, inventory


def _host_subjects():
    return (
        subject(pod(hostNetwork=True, hostPID=True)),
        subject(pod(hostNetwork=True), namespace='team-b'),
        subject(pod(hostPID=True), kind='apps/deployments'),
        subject(None, name='unreadable'),
    )


def test_host_flags_share_a_modern_decision_but_kinds_and_namespaces_stay_distinct():
    finding, _ = _assess(_HOST, *_host_subjects())
    paths = {path_of(item) for item in finding.flagged}
    assert paths == {
        'workloads.namespaces.team-a.apps/deployments.sample.workload.spec.template.spec',
        'workloads.namespaces.team-a.core/pods.sample.workload.spec',
        'workloads.namespaces.team-b.core/pods.sample.workload.spec',
    }
    checked, = (item for item in finding.flagged if item.resource.kind == 'core/pods'
                and item.resource.within == ('namespaces', 'team-a'))
    assert checked.evidence.values['hostNetwork'] is True and checked.evidence.values['hostPID'] is True
    assert finding.numbers == (4, 3, 0, 1, 0, 0)


def test_exact_modern_resource_exception_preserves_other_findings_and_unknowns():
    finding, inventory = _assess(_HOST, *_host_subjects())
    target, = (item for item in finding.flagged if item.resource.kind == 'apps/deployments')
    unknown, = finding.with_outcome(Outcome.UNKNOWN)
    accepted = {'workloads': {_HOST: [path_of(target), path_of(unknown)]}}
    after, = accept([finding], accepted, inventory)
    assert after.excepted == (target,)
    assert after.numbers == (4, 2, 1, 1, 0, 0)
    assert after.with_outcome(Outcome.UNKNOWN) == (unknown,)
    assert after.status is FindingStatus.FLAGGED and after.lacks_data
    assert {item.resource.kind for item in after.flagged} == {'core/pods'}


@pytest.mark.parametrize(('service', 'rule'), (
    ('pod', 'pod-host-pid-true'),
    ('workloads', 'pod-host-network-true'),
    ('pod', _HOST),
))
def test_historical_service_or_rule_key_cannot_authorize_a_modern_exception(service, rule):
    finding, inventory = _assess(_HOST, *_host_subjects())
    accepted = {service: {rule: [path_of(item) for item in finding.flagged]}}
    assert accept([finding], accepted, inventory) == (finding,)


def _two_containers(reversed_order=False):
    app = container({'runAsNonRoot': False, 'runAsUser': 101}, name='app')
    sidecar = container({'runAsNonRoot': True, 'runAsUser': 0}, name='sidecar')
    return subject(pod(containers=[sidecar, app] if reversed_order else [app, sidecar]))


def test_container_name_and_evidence_survive_reordering_and_duplicate_names_fail_closed():
    finding, _ = _assess(_USER, _two_containers())
    reordered, _ = _assess(_USER, _two_containers(reversed_order=True))
    assert finding == reordered
    assert [(item.key, item.evidence.values['runAsUser']) for item in finding.flagged] == [('app', 101), ('sidecar', 0)]
    duplicate = subject(pod(containers=[container({'runAsUser': 0}), container({'runAsNonRoot': True})]))
    ambiguous, _ = _assess(_USER, duplicate)
    check, = ambiguous.items
    assert ambiguous.status is FindingStatus.INCOMPLETE and not check.key
    assert check.evidence.values['reason'] == 'InvalidContainerIdentity'


def test_container_names_are_not_shared_exception_keys():
    finding, inventory = _assess(_USER, _two_containers())
    app, sidecar = finding.flagged
    assert path_of(app) == path_of(sidecar)
    accepted = {'workloads': {_USER: [f'{path_of(app)} {app.key}']}}
    assert accept([finding], accepted, inventory) == (finding,)


def test_modern_resource_path_alone_cannot_prove_instance_equivalence():
    original = _two_containers()
    recreated = replace(original, properties={**original.properties, 'uid': 'new-instance'})
    prior, _ = _assess(_USER, original)
    current, _ = _assess(_USER, recreated)
    assert {path_of(item) for item in prior.flagged} == {path_of(item) for item in current.flagged}
    assert {item.evidence.values['uid'] for item in current.flagged} == {'new-instance'}
    assert {item.evidence.values['uid'] for item in prior.flagged} == {original.properties['uid']}


def test_schema_one_object_observation_is_insufficient_for_container_evidence():
    finding, inventory = _assess(_USER, _two_containers())
    results = Results(ACCOUNT, RUN, ('workloads',), inventory, (finding,))
    restored, = from_schema_1(to_schema_1(results)).results.findings
    assert restored.numbers == finding.numbers
    assert {item.key for item in restored.flagged} == {'app', 'sidecar'}
    assert len({item.evidence.values['runAsUser'] for item in restored.flagged}) == 1
    assert len({item.evidence.values['runAsUser'] for item in finding.flagged}) == 2


def test_schema_one_shared_item_path_cannot_represent_multiple_undetermined_members():
    undecided = subject(pod(os='unrecognized', containers=[{'name': 'app'}, {'name': 'sidecar'}]))
    finding, inventory = _assess(_USER, undecided)
    results = Results(ACCOUNT, RUN, ('workloads',), inventory, (finding,))
    restored, = from_schema_1(to_schema_1(results)).results.findings
    assert finding.numbers == (2, 0, 0, 2, 0, 0)
    assert restored.status is FindingStatus.INCOMPLETE
    assert restored.numbers == (2, 0, 0, 1, 1, 0)
