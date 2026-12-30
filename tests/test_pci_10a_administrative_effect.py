"""Scope and completeness of administrative binding declarations."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Gap, GapStatus, Outcome
from piarun.rules.kubernetes.identity_profile import BindingGrant, Principal, RoleIdentity
from tests.test_pci_10a_identity import IDENTITY, PROFILE, RBAC, USER, assess, binding, role


RESOURCE_VERBS = ('get', 'list', 'watch', 'create', 'update', 'patch', 'delete', 'deletecollection')


def permissions(verbs, resources, groups=(RBAC,)):
    return {'verbs': verbs, 'apiGroups': groups, 'resources': resources}


@pytest.mark.parametrize(('declarations', 'condition'), (
    ((permissions(RESOURCE_VERBS, ['*'], ['*']),), 'AllResources'),
    ((permissions(RESOURCE_VERBS[:4], ['*'], ['*']), permissions(RESOURCE_VERBS[4:], ['*'], ['*'])), 'AllResources'),
    ((permissions(['*'], ['*'], ['', 'apps', RBAC]),), 'RoleEscalation'),
    ((permissions(['escalate', 'patch'], ['roles']),), 'RoleEscalation'),
    ((permissions(['escalate'], ['roles']), permissions(['update'], ['roles'])), 'RoleEscalation'),
    ((permissions(['bind', 'create'], ['roles', 'rolebindings']),), 'RoleBinding'),
    ((permissions(['bind'], ['clusterroles']), permissions(['patch'], ['rolebindings'])), 'RoleBinding'),
))
def test_administrative_rules_are_combined_and_retained_in_scope(declarations, condition):
    bound = binding(USER, role_kind='ClusterRole')
    observed = role(*declarations, namespace=None)
    finding = assess('01', [bound, observed])
    item, = finding.flagged
    assert item.resource == bound.ref
    assert item.evidence.values['bindingNamespace'] == 'team-a'
    assert len(item.evidence.values['administrativeConditions'][condition]) == len(declarations)
    grant = BindingGrant('access', 'team-a', RoleIdentity('maintainer'), Principal('User', USER['name']))
    profile = replace(PROFILE, bindings=replace(PROFILE.bindings, administrative=frozenset({grant})))
    assert assess('01', [bound, observed], profile=profile).status is FindingStatus.SECURE


@pytest.mark.parametrize('omitted', RESOURCE_VERBS)
def test_universal_resource_condition_needs_every_verb(omitted):
    observed = role(permissions([verb for verb in RESOURCE_VERBS if verb != omitted], ['*'], ['*']))
    assert assess('01', [binding(USER), observed]).status is FindingStatus.SECURE


@pytest.mark.parametrize('rules', (
    (permissions(['escalate', 'create'], ['roles']),),
    (permissions(['escalate'], ['roles']),),
    (permissions(['patch'], ['roles']),),
    (permissions(['escalate'], ['roles']), permissions(['patch'], ['clusterroles'])),
    (permissions(['bind'], ['clusterroles']),),
    (permissions(['create'], ['rolebindings']),),
    (permissions(['bind'], ['roles']), permissions(['create'], ['clusterrolebindings'])),
    ({**permissions(['escalate', 'patch'], ['roles']), 'resourceNames': ['sample']},),
    ({**permissions(['bind'], ['roles']), 'resourceNames': ['sample']}, permissions(['patch'], ['rolebindings'])),
))
def test_admin_conditions_require_unrestricted_compatible_permissions(rules):
    bound = binding(USER, role_kind='ClusterRole', namespace=None)
    observed = role(*rules, namespace=None)
    assert assess('01', [bound, observed]).status is FindingStatus.SECURE


def test_a_rolebinding_does_not_confer_cluster_object_mutation():
    observed = role(permissions(['escalate', 'patch'], ['clusterroles']), namespace=None)
    namespace_grant = binding(USER, role_kind='ClusterRole')
    cluster_grant = binding(USER, role_kind='ClusterRole', namespace=None)
    assert assess('01', [namespace_grant, observed]).status is FindingStatus.SECURE
    assert assess('01', [cluster_grant, observed]).flagged[0].resource == cluster_grant.ref


@pytest.mark.parametrize('role_readable', (False, True))
def test_classification_survives_missing_or_incomplete_role(role_readable):
    bound = binding(USER, role_kind='ClusterRole', target='cluster-admin', namespace=None)
    classified = RoleIdentity('cluster-admin')
    profile = replace(PROFILE, bindings=replace(PROFILE.bindings, administrative_roles=frozenset({classified})))
    parts = [bound, role({'verbs': []}, name='cluster-admin', namespace=None)] if role_readable else [bound]
    finding = assess('01', parts, profile=profile)
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.flagged[0].evidence.values['profileClassified'] is True
    assert finding.flagged[0].evidence.values['unresolved'] == (
        'InvalidPolicyRuleShape' if role_readable else 'ReferencedRoleUnavailable',
    )
    assert assess('01', parts).status is FindingStatus.INCOMPLETE

    grant = BindingGrant('access', None, classified, Principal('User', USER['name']))
    approved = replace(profile, bindings=replace(profile.bindings, administrative=frozenset({grant})))
    assert assess('01', parts, profile=approved).items[0].outcome is Outcome.SECURE
    gap = Gap(IDENTITY, GapStatus.DENIED, 'ListDenied', '/apis/rbac.authorization.k8s.io/v1/clusterroles')
    assert assess('01', parts, profile=approved, gaps=(gap,)).lacks_data
