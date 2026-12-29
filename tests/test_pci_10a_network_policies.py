"""Synthetic NetworkPolicy semantics, namespace scope, and partial evidence."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Gap, GapStatus
from piarun.rules.kubernetes.network_profile import BroadRuleApproval, NamespacedName
from tests.test_pci_10a_network import NETWORK, POD, POLICY, PROFILE, assess, projected


_POLICY_PATH = '/apis/networking.k8s.io/v1/namespaces/team-a/networkpolicies'


def test_policy_selection_is_namespace_local_with_additive_policies_and_binary_directions():
    default_ingress = projected('networkpolicies', {'egress': [], 'podSelector': {}}, scope=('team-a', 'ingress'))
    egress = projected('networkpolicies', {'policyTypes': ['Egress']}, scope=('team-a', 'egress'))
    wrong_namespace = projected('networkpolicies', POLICY, scope=('team-b', 'egress'))
    resources = (POD, default_ingress, wrong_namespace)
    ingress = assess('03', resources).items[0].evidence.values
    assert [(policy['name'], policy['policyTypes']) for policy in ingress['selectingPolicies']] == [('ingress', ('Ingress',))]
    assert assess('05', resources).status is FindingStatus.FLAGGED
    assert assess('05', [*resources, egress]).status is FindingStatus.SECURE
    implicit_egress = projected('networkpolicies', {'egress': [{}]})
    assert assess('05', [POD, implicit_egress]).status is FindingStatus.SECURE


def test_compound_selectors_and_namespace_labels_use_observed_scope():
    labels = {'team': 'protected'}
    ns = projected('namespaces', None, scope=(None, 'team-a'), labels=labels)
    profile = replace(PROFILE, policies=replace(PROFILE.policies, namespace_labels=labels))
    policy = projected('networkpolicies', {'podSelector': {'matchLabels': {'app': 'shop'}, 'matchExpressions': [
        {'key': 'blocked', 'operator': 'NotIn', 'values': ['yes']},
        {'key': 'app', 'operator': 'Exists'}, {'key': 'disabled', 'operator': 'DoesNotExist'},
    ]}})
    assert assess('03', [POD, policy, ns], profile=profile).status is FindingStatus.SECURE
    assert assess('03', [POD, policy], profile=profile).status is FindingStatus.INCOMPLETE
    changed = projected('pods', {}, labels={'app': 'shop', 'disabled': 'yes'})
    assert assess('03', [changed, policy, ns], profile=profile).status is FindingStatus.FLAGGED


def test_a_denied_or_unselected_policy_list_cannot_establish_unselected_pods():
    denied = Gap(NETWORK, GapStatus.DENIED, 'ListDenied', _POLICY_PATH)
    assert assess('03', [POD], complete=()).status is FindingStatus.INCOMPLETE
    assert assess('03', [POD, denied]).status is FindingStatus.INCOMPLETE
    complete_in_other_namespace = assess('05', [POD], complete=('team-b',))
    assert complete_in_other_namespace.status is FindingStatus.INCOMPLETE
    certain_selection = assess('03', [POD, projected('networkpolicies', POLICY), denied], complete=())
    assert certain_selection.status is FindingStatus.SECURE
    host_network = projected('pods', {'hostNetwork': True})
    assert assess('05', [host_network], complete=()).status is FindingStatus.NOT_APPLICABLE
    unsupported = replace(PROFILE, policies=replace(PROFILE.policies, supported_directions=frozenset({'Ingress'})))
    assert assess('05', [POD], profile=unsupported).status is FindingStatus.INCOMPLETE


@pytest.mark.parametrize(('rule', 'status'), (
    ({'from': [{'namespaceSelector': {}}], 'ports': [{'port': 443}]}, FindingStatus.FLAGGED),
    ({'from': [{'podSelector': {}}], 'ports': [{'port': 443}]}, FindingStatus.FLAGGED),
    ({'from': [{'podSelector': {'matchLabels': {'app': 'proxy'}}}], 'ports': [{'protocol': 'UDP'}]}, FindingStatus.FLAGGED),
    ({'from': [{'ipBlock': {'cidr': '192.0.2.0/24'}}], 'ports': [{'port': 443, 'endPort': 445}]}, FindingStatus.SECURE),
    ({'from': [{'ipBlock': {'cidr': '192.0.2.0/24'}}], 'ports': [{'port': 445, 'endPort': 443}]}, FindingStatus.INCOMPLETE),
    ({'from': [{'ipBlock': {'cidr': '192.0.2.0/24', 'except': ['2001:db8::/64']}}]}, FindingStatus.INCOMPLETE),
    ({'from': [{'namespaceSelector': {}, 'ipBlock': {'cidr': '192.0.2.0/24'}}]}, FindingStatus.INCOMPLETE),
))
def test_peers_ports_and_address_families_have_independent_breadth_semantics(rule, status):
    policy = projected('networkpolicies', {**POLICY, 'ingress': [rule]})
    assert assess('04', [policy]).status is status


def test_cidr_exclusions_can_narrow_a_supernet_to_approved_ranges():
    allowed = {'ipBlock': {'cidr': '192.0.2.0/23', 'except': ['192.0.3.0/24']}}
    narrow = projected('networkpolicies', {'ingress': [{'from': [allowed], 'ports': [{'port': 53, 'protocol': 'UDP'}]}]})
    assert assess('04', [narrow]).status is FindingStatus.SECURE
    unapproved = {'ipBlock': {'cidr': '192.0.2.0/23', 'except': ['192.0.3.0/25']}}
    broad = projected('networkpolicies', {'ingress': [{'from': [unapproved], 'ports': [{'port': 53, 'protocol': 'UDP'}]}]})
    assert assess('04', [broad]).flagged[0].evidence.values['violations'][0]['breadth'] == ('UnapprovedCIDR',)


def test_broad_approval_is_exact_by_namespace_direction_and_rule_declaration():
    approved = {'ports': [{'port': 443}]}
    grant = BroadRuleApproval(NamespacedName('team-a', 'app'), 'Ingress', approved)
    profile = replace(PROFILE, policies=replace(PROFILE.policies, broad_approvals=frozenset({grant})))
    permitted = projected('networkpolicies', {'ingress': [approved]})
    assert assess('04', [permitted], profile=profile).status is FindingStatus.SECURE
    for changed in (projected('networkpolicies', {'egress': [approved]}),
                    projected('networkpolicies', {'ingress': [approved]}, scope=('team-b', 'app')),
                    projected('networkpolicies', {'ingress': [{'ports': [{'port': 80}]}]})):
        assert assess('04', [changed], profile=profile).status is FindingStatus.FLAGGED
