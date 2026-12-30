"""Four outcomes for each identity requirement using independently expected declarations."""

from dataclasses import replace

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import GLOBAL, FindingStatus, Inventory, Outcome, Place, Setting
from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.normalize import normalize
from piarun.providers.kubernetes.projection import ListRequest
from piarun.rules.kubernetes.identity import identity_rules
from piarun.rules.kubernetes.identity_profile import BindingPolicy, IdentityProfile, RolePolicy, TokenPolicy


ACCOUNT = Place('kubernetes', 'synthetic-identity')
IDENTITY = replace(ACCOUNT, service='identity', region=GLOBAL)
WORKLOADS = replace(ACCOUNT, service='workloads', region=GLOBAL)
CLUSTER = replace(ACCOUNT, service='cluster', region=GLOBAL)
RBAC = 'rbac.authorization.k8s.io'
PROFILE = IdentityProfile('identity-v1.1-test', RolePolicy(frozenset(), frozenset(), frozenset()),
                          BindingPolicy(administrative=frozenset(), broad_groups=frozenset({'system:authenticated'})),
                          TokenPolicy(frozenset(), frozenset()))


def projected(resource, name, namespace=None, *, group='', **fields):
    place = WORKLOADS if resource in ('pods', 'deployments', 'cronjobs') else IDENTITY
    metadata = {'name': name, 'uid': f'uid-{namespace}-{name}'}
    if namespace is not None:
        metadata['namespace'] = namespace
    return normalize(place, ListRequest(ApiResource(group, resource), namespace), {'metadata': metadata, **fields})


def role(*rules, name='maintainer', namespace='team-a', **fields):
    fields.setdefault('rules', rules)
    kind = 'clusterroles' if namespace is None else 'roles'
    return projected(kind, name, namespace, group=RBAC, **fields)


def binding(subject, *, namespace='team-a', role_kind='Role', target='maintainer'):
    kind = 'clusterrolebindings' if namespace is None else 'rolebindings'
    return projected(kind, 'access', namespace, group=RBAC, subjects=[subject],
                     roleRef={'apiGroup': RBAC, 'kind': role_kind, 'name': target})


def pod(spec, *, namespace='team-a', name='widget'):
    return projected('pods', name, namespace, spec=spec)


def account(name='default', namespace='team-a', **fields):
    return projected('serviceaccounts', name, namespace, **fields)


def assess(control, resources, *, profile=PROFILE, version='v1.37.4', gaps=()):
    settings = () if version is None else (Setting(CLUSTER, ('serverVersion',), version),)
    inventory = Inventory(tuple(resources), gaps, settings)
    rule, = (rule for rule in identity_rules(profile) if rule.id == f'KSPM-ID-{control}')
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, [rule])
    return finding


USER = {'kind': 'User', 'name': 'synthetic-operator'}
BROAD_GROUP = {'kind': 'Group', 'name': 'system:authenticated'}
READ_PODS = {'apiGroups': [''], 'resources': ['pods'], 'verbs': ['get']}
ADMIN = {'apiGroups': ['*'], 'resources': ['*'], 'verbs': ['*']}
SECRET_READ = {'apiGroups': [''], 'resources': ['secrets'], 'verbs': ['get'], 'resourceNames': ['named-secret']}
BIND = {'apiGroups': [RBAC], 'resources': ['roles'], 'verbs': ['bind']}
PROJECTION = {'volumes': [{'name': 'api', 'sourceType': 'projected',
                           'serviceAccountTokens': [{'origin': 'explicit', 'audienceClass': 'api-server',
                                                     'expirationSeconds': 1800}]}]}


@pytest.mark.parametrize(('control', 'secure', 'insecure', 'unknown'), (
    ('01', (binding(USER), role(READ_PODS)), (binding(USER), role(ADMIN)), (binding(USER),)),
    ('02', (role(READ_PODS),), (role(ADMIN),), (role({'resources': ['pods']}),)),
    ('03', (pod({'automountServiceAccountToken': False}),), (pod({}), account()), (pod({}),)),
    ('04', (role(READ_PODS),), (role(SECRET_READ),), (role({'resources': ['secrets']}),)),
    ('05', (role(READ_PODS),), (role(BIND),), (role({'apiGroups': [RBAC], 'verbs': ['bind']}),)),
    ('06', (pod({'volumes': [{'name': 'empty', 'sourceType': 'emptyDir'}]}),), (pod(PROJECTION),),
     (pod({'volumes': [{'name': 'unknown'}]}),)),
    ('07', (binding(USER),), (binding(BROAD_GROUP),), (binding({'kind': 'Group'}),)),
))
def test_each_control_has_all_four_outcomes_with_scoped_evidence(control, secure, insecure, unknown):
    excluded = replace(PROFILE, excluded_namespaces=frozenset({'team-a'}))
    cases = (
        (secure, PROFILE, Outcome.SECURE, FindingStatus.SECURE, 0),
        (insecure, PROFILE, Outcome.INSECURE, FindingStatus.FLAGGED, 1),
        (unknown, PROFILE, Outcome.UNKNOWN, FindingStatus.INCOMPLETE, 0),
        (insecure, excluded, Outcome.NOT_APPLICABLE, FindingStatus.NOT_APPLICABLE, 0),
    )
    for resources, profile, outcome, status, flagged in cases:
        finding = assess(control, resources, profile=profile)
        checked, = finding.items
        assert finding.rule_id == f'KSPM-ID-{control}' and finding.status is status
        assert finding.level.value == ('danger' if control in ('01', '04', '05') else 'warning')
        assert finding.numbers.checked == 1 and finding.numbers.flagged == flagged
        assert checked.outcome is outcome and checked.resource == resources[0].ref
        assert checked.resource.within == ('namespaces', 'team-a')
        assert checked.evidence.values['uid'] == resources[0].properties['uid']
        assert checked.evidence.values['profile'] == profile.revision
    assert assess(control, ()).status is FindingStatus.NOT_APPLICABLE


@pytest.mark.parametrize('control', ('01', '02', '03', '04', '05', '06', '07'))
def test_missing_policy_is_unknown_for_a_collected_subject(control):
    subjects = (binding(USER), role(READ_PODS), pod({}))
    profile = IdentityProfile('review-pending', bindings=BindingPolicy(broad_identities=None))
    finding = assess(control, subjects, profile=profile)
    assert finding.status is FindingStatus.INCOMPLETE and finding.numbers.unknown == 1
    assert finding.items[0].evidence.values['reason'].endswith('PolicyUnavailable')
