"""Projection boundaries and selector outcomes for absent and elided labels."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus
from piarun.rules.kubernetes.label_evidence import UncoveredLabels, read_labels
from piarun.rules.kubernetes.network_selectors import matches
from tests.test_pci_10a_cluster import MATCH, assess as assess_cluster, binding, projected as project_cluster, validation
from tests.test_pci_10a_collection import NAMESPACES, PODS_A, Reader, collect, item, page
from tests.test_pci_10a_network import PROFILE, assess, projected


def expression(operator, key='tier'):
    values = {'values': ('db',)} if operator in ('In', 'NotIn') else {}
    return {'matchExpressions': ({'key': key, 'operator': operator, **values},)}


@pytest.mark.parametrize('kind', ('pods', 'namespaces'))
@pytest.mark.parametrize(('selector', 'absent'), (
    ({'matchLabels': {'tier': 'db'}}, False), (expression('In'), False), (expression('NotIn'), True),
    (expression('Exists'), False), (expression('DoesNotExist'), True),
))
def test_uncovered_is_distinct_from_covered_absence(kind, selector, absent):
    scope = ('team-a', 'workload') if kind == 'pods' else (None, 'team-a')
    spec = {} if kind == 'pods' else None
    observed = projected(kind, spec, scope=scope, label_coverage=frozenset({'tier'}))
    elided = projected(kind, spec, scope=scope, label_coverage=None)
    assert matches(selector, read_labels(observed)) is absent
    with pytest.raises(UncoveredLabels) as error:
        matches(selector, read_labels(elided))
    assert error.value.keys == ('tier',)


def test_known_false_requirement_decides_despite_an_uncovered_requirement():
    observed = projected('pods', {}, labels={'region': 'here'}, label_coverage=frozenset({'region'}))
    selector = {'matchLabels': {'region': 'there'}, **expression('NotIn')}
    assert matches(selector, read_labels(observed)) is False


@pytest.mark.parametrize('control', ('03', '05'))
def test_isolation_requires_covered_label_keys_or_a_definite_selecting_policy(control):
    observed = projected('pods', {}, label_coverage=None)
    uncertain = projected('networkpolicies', {'podSelector': expression('NotIn'), 'policyTypes': ['Ingress', 'Egress']})
    definitive = projected('networkpolicies', {'podSelector': {}, 'policyTypes': ['Ingress', 'Egress']},
                           scope=('team-a', 'definite'))
    finding = assess(control, [observed, uncertain])
    assert finding.status is FindingStatus.INCOMPLETE
    values = finding.items[0].evidence.values
    assert values['unresolvedPolicies'][0]['uncoveredLabelKeys'] == ('tier',)
    established = assess(control, [observed, uncertain, definitive])
    assert established.status is FindingStatus.SECURE
    assert established.items[0].evidence.values['selectingPolicies'][0]['name'] == 'definite'


def test_protected_namespace_selector_needs_its_label_key():
    profile = replace(PROFILE, policies=replace(PROFILE.policies, namespace_labels={'tier': 'protected'}))
    namespace = projected('namespaces', None, scope=(None, 'team-a'), label_coverage=None)
    observed = projected('pods', {})
    policy = projected('networkpolicies', {'podSelector': {}})
    for control, subject in (('03', observed), ('04', policy), ('05', observed)):
        finding = assess(control, [namespace, subject], profile=profile)
        assert finding.status is FindingStatus.INCOMPLETE
        assert finding.items[0].evidence.values['uncoveredLabelKeys'] == ('tier',)


@pytest.mark.parametrize(('control', 'key'), (('AD-01', 'enforce'), ('AD-03', 'enforce-version')))
def test_namespace_enforcement_requires_covered_labels(control, key):
    enforce = 'pod-security.kubernetes.io/enforce'
    coverage = frozenset({enforce}) if control == 'AD-03' else None
    labels = {enforce: 'restricted'} if coverage else {}
    namespace = project_cluster('namespaces', 'team-a', labels=labels, label_coverage=coverage)
    finding = assess_cluster(control, [namespace])
    assert finding.status is FindingStatus.INCOMPLETE
    assert finding.items[0].evidence.values['uncoveredLabelKeys'] == (f'pod-security.kubernetes.io/{key}',)


@pytest.mark.parametrize('control', ('AD-02', 'AD-04'))
@pytest.mark.parametrize('subject', ('policy', 'binding'))
def test_admission_reports_elided_keys_in_policy_or_binding_scope(control, subject):
    namespace = project_cluster('namespaces', 'team-a', label_coverage=None)
    match = {'namespaceSelector': expression('DoesNotExist')}
    policy = validation(matchConstraints={**MATCH, **match}) if subject == 'policy' else validation()
    attachment = binding(matchResources=match) if subject == 'binding' else binding()
    finding = assess_cluster(control, [namespace, policy, attachment])
    assert finding.status is FindingStatus.INCOMPLETE
    row = finding.items[0].evidence.values['unresolved'][0]
    proof = row if subject == 'policy' else row['bindings'][0]
    assert proof['uncoveredLabelKeys'] == ('tier',)


def test_projection_rejects_labels_outside_coverage_and_retains_covered_keys(monkeypatch):
    accepted, extra = item('accepted', 'pod-a', 'team-a'), item('rejected', 'pod-b', 'team-a')
    accepted['metadata']['labels'] = {'tier': 'frontend'}
    extra['metadata']['labels'] = {'tier': 'frontend', 'excluded': 'value'}
    reader = Reader({NAMESPACES: [page(item('team-a', 'ns-a'))],
                     PODS_A: [page(accepted, extra, label_coverage=frozenset({'tier'}))]})
    inventory, _ = collect(monkeypatch, reader, {'workloads'})
    pod, = tuple(inventory.of_kind('workloads', ('core/pods',)))
    assert pod.ref.id == 'accepted' and pod.properties['labelCoverage'] == ('tier',)
    assert any(gap.reason == 'InvalidProjectedItem' for gap in inventory.gaps)
