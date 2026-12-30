"""KSPM-ID-05 and constrained impersonation. The table is written by hand from ticket PCI-10A.19 and Kubernetes v1.37.4."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Outcome
from piarun.rules.kubernetes.identity_profile import PolicyRule, RoleApproval, RoleIdentity
from tests.test_pci_10a_identity import PROFILE, READ_PODS, assess, role


GROUP = 'authentication.k8s.io'
GRANTS = (
    ('impersonate:user-info', 'users'), ('impersonate:user-info', 'groups'), ('impersonate:user-info', 'uids'),
    ('impersonate:user-info', 'userextras/scopes'), ('impersonate:serviceaccount', 'serviceaccounts'),
    ('impersonate:arbitrary-node', 'nodes'), ('impersonate:associated-node', 'nodes'),
)
RESOURCES = ('users', 'groups', 'uids', 'userextras/scopes', 'serviceaccounts', 'nodes')
VERBS = ('impersonate:user-info', 'impersonate:serviceaccount', 'impersonate:arbitrary-node', 'impersonate:associated-node')
OTHER_MODE = tuple((verb, resource) for verb in VERBS for resource in RESOURCES if (verb, resource) not in GRANTS)


def grant(verb, resource, group=GROUP, **fields):
    return {'apiGroups': [group], 'resources': [resource], 'verbs': [verb], **fields}


def outcome(declaration, **options):
    return assess('05', [role(declaration, namespace=None)], **options).items[0].outcome


@pytest.mark.parametrize(('verb', 'resource'), GRANTS)
@pytest.mark.parametrize('namespace', (None, 'team-a'), ids=('ClusterRole', 'Role'))
def test_each_constrained_grant_is_flagged_unless_exactly_approved(verb, resource, namespace):
    declared = role(grant(verb, resource), namespace=namespace)
    finding = assess('05', [declared])
    assert finding.status is FindingStatus.FLAGGED and finding.level.value == 'danger' and not finding.lacks_data
    violation, = finding.flagged[0].evidence.values['violations']
    assert (violation['verbs'], violation['resources'], violation['apiGroups']) == ((verb,), (resource,), (GROUP,))
    exact = PolicyRule(frozenset({verb}), frozenset({GROUP}), frozenset({resource}))
    for approved, status in ((exact, FindingStatus.SECURE),
                             (replace(exact, resource_names=frozenset({'other'})), FindingStatus.FLAGGED)):
        approval = RoleApproval(RoleIdentity('maintainer', namespace), approved)
        policy = replace(PROFILE, roles=replace(PROFILE.roles, delegation=frozenset({approval})))
        assert assess('05', [declared], profile=policy).status is status


@pytest.mark.parametrize('resource', RESOURCES)
def test_verb_wildcard_includes_the_constrained_verbs(resource):
    assert outcome(grant('*', resource)) is Outcome.INSECURE


@pytest.mark.parametrize('verb', VERBS)
def test_wildcard_group_or_resource_includes_the_constrained_resources(verb):
    resource = dict(GRANTS)[verb]
    assert outcome(grant(verb, resource, group='*')) is Outcome.INSECURE
    assert outcome(grant(verb, '*')) is Outcome.INSECURE


def test_subresource_wildcard_covers_a_user_extra_key_only():
    assert outcome(grant('impersonate:user-info', '*/scopes')) is Outcome.INSECURE
    assert outcome(grant('impersonate:serviceaccount', '*/scopes')) is Outcome.SECURE


@pytest.mark.parametrize(('verb', 'resource'), OTHER_MODE)
def test_a_verb_on_a_resource_of_another_mode_is_not_flagged(verb, resource):
    assert outcome(grant(verb, resource)) is Outcome.SECURE


@pytest.mark.parametrize('declaration', (
    grant('impersonate-on:user-info:list', 'pods', group=''), grant('impersonate-on:user-info:list', 'users'),
    grant('impersonate:*', 'users'), grant('impersonate:other', 'users'), grant('impersonate:user-info', 'tokenreviews'),
), ids=lambda declaration: '-'.join((declaration['verbs'][0], declaration['resources'][0])))
def test_action_grants_and_verbs_that_match_nothing_are_not_flagged(declaration):
    assert outcome(declaration) is Outcome.SECURE


@pytest.mark.parametrize(('verb', 'resource'), GRANTS)
@pytest.mark.parametrize('group', ('', 'example.org'), ids=('core', 'unrelated'))
def test_constrained_verbs_in_another_api_group_are_not_flagged(verb, resource, group):
    assert outcome(grant(verb, resource, group=group)) is Outcome.SECURE


@pytest.mark.parametrize('version', ('v1.35.9', 'v1.36.8', 'v1.37.4', None))
def test_the_declaration_decides_for_every_server_version(version):
    assert outcome(grant('impersonate:arbitrary-node', 'nodes'), version=version) is Outcome.INSECURE


def test_resource_names_are_kept_in_the_evidence():
    limited = grant('impersonate:serviceaccount', 'serviceaccounts', resourceNames=['deployer', 'builder'])
    violation, = assess('05', [role(limited)]).flagged[0].evidence.values['violations']
    assert violation['resourceNames'] == ('builder', 'deployer')


def test_unreadable_rule_leaves_the_grant_flagged_and_the_coverage_incomplete():
    finding = assess('05', [role(grant('impersonate:user-info', 'uids'), {'verbs': []})])
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    assert finding.flagged[0].evidence.values['unresolved'] == ('InvalidPolicyRuleShape',)
    assert assess('05', [role(READ_PODS, {'verbs': []})]).status is FindingStatus.INCOMPLETE


@pytest.mark.parametrize(('group', 'resource', 'expected'), (
    ('', 'users', Outcome.INSECURE), ('', 'groups', Outcome.INSECURE), ('', 'serviceaccounts', Outcome.INSECURE),
    (GROUP, 'uids', Outcome.INSECURE), (GROUP, 'userextras/scopes', Outcome.INSECURE),
    (GROUP, 'users', Outcome.SECURE), (GROUP, 'nodes', Outcome.SECURE), ('', 'nodes', Outcome.SECURE),
))
def test_the_older_verb_keeps_its_results(group, resource, expected):
    assert outcome(grant('impersonate', resource, group=group)) is expected
