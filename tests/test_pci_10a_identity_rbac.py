"""Binding scope, observed aggregate permissions and exact role approvals."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Gap, GapStatus, Outcome
from piarun.rules.kubernetes.identity_profile import BindingGrant, PolicyRule, Principal, RoleApproval, RoleIdentity
from tests.test_pci_10a_identity import (
    ADMIN, BROAD_GROUP, IDENTITY, PROFILE, RBAC, READ_PODS, SECRET_READ, USER, assess, binding, projected, role,
)


def test_same_role_name_in_another_namespace_does_not_change_the_grant():
    roles = (role(ADMIN, namespace='team-b'), role(READ_PODS))
    finding = assess('01', [binding(USER), *roles])
    assert finding.status is FindingStatus.SECURE
    assert finding.items[0].evidence.values['roleNamespace'] == 'team-a'
    missing = assess('01', [binding(USER), roles[0]])
    assert missing.items[0].evidence.values['reason'] == 'ReferencedRoleUnavailable'


def test_cluster_role_binding_approval_cannot_authorize_a_different_effective_scope():
    grant = BindingGrant('access', 'team-a', RoleIdentity('maintainer'), Principal('User', USER['name']))
    policy = replace(PROFILE, bindings=replace(PROFILE.bindings, administrative=frozenset({grant})))
    cluster_role = role(ADMIN, namespace=None)
    scoped = binding(USER, role_kind='ClusterRole')
    cluster = binding(USER, namespace=None, role_kind='ClusterRole')
    assert assess('01', [scoped, cluster_role], profile=policy).status is FindingStatus.SECURE
    finding = assess('01', [cluster_role, cluster], profile=policy)
    evidence = finding.flagged[0].evidence.values
    assert evidence['bindingNamespace'] is None and evidence['roleNamespace'] is None
    assert evidence['roleUid'] == cluster_role.properties['uid'] and evidence['violations'][0]['name'] == USER['name']


def test_broad_group_approval_is_specific_to_binding_scope_target_and_principal():
    grant = BindingGrant('access', 'team-a', RoleIdentity('discovery'), Principal('Group', BROAD_GROUP['name']))
    policy = replace(PROFILE, bindings=replace(PROFILE.bindings, group_grants=frozenset({grant})))
    approved = binding(BROAD_GROUP, target='discovery', role_kind='ClusterRole')
    wrong_role = binding(BROAD_GROUP, target='admin', role_kind='ClusterRole')
    wrong_scope = binding(BROAD_GROUP, target='discovery', role_kind='ClusterRole', namespace='team-b')
    assert assess('07', [approved], profile=policy).status is FindingStatus.SECURE
    for changed in (wrong_role, wrong_scope):
        assert assess('07', [changed], profile=policy).status is FindingStatus.FLAGGED


def test_service_account_principal_is_scoped_and_cluster_binding_requires_its_namespace():
    principal = {'kind': 'ServiceAccount', 'name': 'builder'}
    cluster_role = role(ADMIN, namespace=None)
    scoped = binding(principal, role_kind='ClusterRole')
    credential = assess('01', [scoped, cluster_role]).flagged[0].evidence.values['violations'][0]
    assert credential == {'kind': 'ServiceAccount', 'name': 'builder', 'namespace': 'team-a'}
    explicit = binding({**principal, 'namespace': 'team-b'}, role_kind='ClusterRole')
    evidence = assess('01', [explicit, cluster_role]).flagged[0].evidence.values['violations'][0]
    assert evidence['namespace'] == 'team-b'
    missing = binding(principal, namespace=None, role_kind='ClusterRole')
    assert assess('01', [missing, cluster_role]).status is FindingStatus.INCOMPLETE


def test_materialized_aggregate_is_evidence_and_selectors_alone_are_not():
    selectors = {'clusterRoleSelectors': [{'matchLabels': {'example.org/aggregate': 'yes'}}]}
    materialized = role(ADMIN, namespace=None, aggregationRule=selectors)
    absent = projected('clusterroles', 'maintainer', group=RBAC, aggregationRule=selectors)
    target = binding(USER, role_kind='ClusterRole')
    for control, dependents in (('01', [target]), ('02', [])):
        assert assess(control, [materialized, *dependents]).flagged[0].evidence.values['aggregated'] is True
        finding = assess(control, [absent, *dependents])
        assert finding.items[0].evidence.values['unresolved'] == ('MaterializedRulesUnavailable',)
        assert finding.status is FindingStatus.INCOMPLETE


def test_credential_approval_is_exact_by_role_scope_resource_names_and_permission():
    grant = PolicyRule(frozenset({'get'}), frozenset({''}), frozenset({'secrets'}), frozenset({'named-secret'}))
    approval = RoleApproval(RoleIdentity('maintainer', 'team-a'), grant)
    policy = replace(PROFILE, roles=replace(PROFILE.roles, credentials=frozenset({approval})))
    assert assess('04', [role(SECRET_READ)], profile=policy).status is FindingStatus.SECURE
    for changed in (role(SECRET_READ, namespace='team-b'), role({**SECRET_READ, 'resourceNames': []})):
        evidence = assess('04', [changed], profile=policy).flagged[0].evidence.values
        assert evidence['violations'][0]['resources'] == ('secrets',)


@pytest.mark.parametrize(('control', 'declaration', 'outcome'), (
    ('02', {**READ_PODS, 'resourceNames': ['*']}, Outcome.SECURE),
    ('02', {'verbs': ['get'], 'nonResourceURLs': ['/healthz/*']}, Outcome.INSECURE),
    ('02', {**READ_PODS, 'resources': ['*/status']}, Outcome.INSECURE),
    ('04', {**SECRET_READ, 'apiGroups': ['example.org']}, Outcome.SECURE),
    ('04', {'apiGroups': [''], 'resources': ['*/token'], 'verbs': ['create']}, Outcome.INSECURE),
    ('04', {'apiGroups': [''], 'resources': ['serviceaccounts/token'], 'verbs': ['list']}, Outcome.SECURE),
    ('05', {'apiGroups': [RBAC], 'resources': ['roles'], 'verbs': ['get']}, Outcome.SECURE),
    ('05', {'apiGroups': [''], 'resources': ['users'], 'verbs': ['impersonate']}, Outcome.INSECURE),
    ('05', {'apiGroups': ['authentication.k8s.io'], 'resources': ['userextras/scopes'], 'verbs': ['impersonate']},
     Outcome.INSECURE),
    ('05', {'apiGroups': ['example.org'], 'resources': ['roles'], 'verbs': ['escalate']}, Outcome.SECURE),
))
def test_permissions_match_kubernetes_groups_verbs_and_subresources(control, declaration, outcome):
    finding = assess(control, [role(declaration, namespace=None)])
    assert finding.items[0].outcome is outcome


def test_confirmed_role_violation_remains_flagged_with_unreadable_permissions():
    gap = Gap(IDENTITY, GapStatus.DENIED, 'ListDenied', '/apis/rbac.authorization.k8s.io/v1/clusterroles')
    finding = assess('02', [role(ADMIN, {'verbs': []})], gaps=(gap,))
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert {problem.reason for problem in finding.gaps} == {'ListDenied', 'IncompleteIdentityEvidence'}
    assert finding.flagged[0].evidence.values['unresolved'] == ('InvalidPolicyRuleShape',)
