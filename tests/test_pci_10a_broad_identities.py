"""Independent expectations for broad RBAC subjects and discovery approvals."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus
from piarun.rules.kubernetes.identity_profile import (
    DISCOVERY_BINDING_GRANTS, BindingGrant, BindingPolicy, IdentityProfile, Principal, RoleIdentity,
)
from tests.test_pci_10a_identity import RBAC, assess, binding, projected


PROFILE = IdentityProfile('broad-identity-policy')


@pytest.mark.parametrize('namespace', ('team-a', None))
@pytest.mark.parametrize(('kind', 'name'), (
    ('User', 'system:anonymous'), ('Group', 'system:unauthenticated'),
    ('Group', 'system:authenticated'), ('Group', 'system:serviceaccounts'),
))
def test_default_identities_are_approved_by_exact_binding(kind, name, namespace):
    role_kind = 'ClusterRole' if namespace is None else 'Role'
    grant = binding({'kind': kind, 'name': name}, namespace=namespace, role_kind=role_kind)
    item, = assess('07', [grant], profile=PROFILE).flagged
    assert item.resource == grant.ref
    assert item.evidence.values['violations'][0]['name'] == name
    approval = BindingGrant('access', namespace, RoleIdentity('maintainer', namespace), Principal(kind, name))
    profile = replace(PROFILE, bindings=BindingPolicy(group_grants=frozenset({approval})))
    assert assess('07', [grant], profile=profile).status is FindingStatus.SECURE


@pytest.mark.parametrize(('kind', 'name'), (('Group', 'system:anonymous'), ('User', 'system:authenticated')))
def test_names_do_not_match_across_identity_kinds(kind, name):
    grant = binding({'kind': kind, 'name': name})
    assert assess('07', [grant], profile=PROFILE).status is FindingStatus.SECURE
    policy = replace(PROFILE, bindings=BindingPolicy(broad_identities=frozenset({Principal(kind, name)})))
    assert assess('07', [grant], profile=policy).status is FindingStatus.FLAGGED


@pytest.mark.parametrize(('name', 'subjects'), (
    ('system:basic-user', ['system:authenticated']),
    ('system:discovery', ['system:authenticated']),
    ('system:public-info-viewer', ['system:authenticated', 'system:unauthenticated']),
))
def test_optional_discovery_approvals_only_cover_documented_grants(name, subjects):
    bound = [{'kind': 'Group', 'name': value} for value in subjects]
    role_ref = {'apiGroup': RBAC, 'kind': 'ClusterRole', 'name': name}
    profile = replace(PROFILE, bindings=BindingPolicy(group_grants=DISCOVERY_BINDING_GRANTS))
    discovery = projected('clusterrolebindings', name, group=RBAC, subjects=bound, roleRef=role_ref)
    assert assess('07', [discovery], profile=PROFILE).status is FindingStatus.FLAGGED
    assert assess('07', [discovery], profile=profile).status is FindingStatus.SECURE
    different = projected('clusterrolebindings', name, group=RBAC, subjects=bound, roleRef={**role_ref, 'name': 'other'})
    assert assess('07', [different], profile=profile).status is FindingStatus.FLAGGED
    extra = {'kind': 'User', 'name': 'system:anonymous'}
    extended = projected('clusterrolebindings', name, group=RBAC, subjects=[*bound, extra], roleRef=role_ref)
    item, = assess('07', [extended], profile=profile).flagged
    assert tuple(row['name'] for row in item.evidence.values['violations']) == ('system:anonymous',)
    scoped = projected('rolebindings', name, 'team-a', group=RBAC, subjects=bound, roleRef=role_ref)
    assert assess('07', [scoped], profile=profile).status is FindingStatus.FLAGGED


def test_unreadable_subject_does_not_hide_observed_broad_grant():
    subjects = [{'kind': 'User', 'name': 'system:anonymous'}, {'kind': 'User'}]
    reference = {'apiGroup': RBAC, 'kind': 'Role', 'name': 'maintainer'}
    grant = projected('rolebindings', 'access', 'team-a', group=RBAC, subjects=subjects, roleRef=reference)
    finding = assess('07', [grant], profile=PROFILE)
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.flagged[0].evidence.values['violations'][0]['name'] == 'system:anonymous'


def test_policy_can_replace_or_extend_identity_defaults_or_be_unavailable():
    original = binding({'kind': 'User', 'name': 'system:anonymous'})
    new = binding({'kind': 'Group', 'name': 'system:serviceaccounts:team-a'})
    no_defaults = replace(PROFILE, bindings=BindingPolicy(broad_identities=frozenset()))
    assert assess('07', [original], profile=no_defaults).status is FindingStatus.SECURE
    extra = replace(PROFILE, bindings=BindingPolicy(broad_groups=frozenset({'system:serviceaccounts:team-a'})))
    assert assess('07', [new], profile=extra).status is FindingStatus.FLAGGED
    assert assess('07', [original], profile=extra).status is FindingStatus.FLAGGED
    missing = replace(PROFILE, bindings=BindingPolicy(broad_identities=None))
    assert assess('07', [original], profile=missing).status is FindingStatus.INCOMPLETE
