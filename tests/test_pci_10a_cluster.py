"""Independent four-outcome contract tests for cluster and admission controls."""

from dataclasses import replace
from datetime import date

import pytest

from piarun.engine.evaluation import AssessmentEngine
from piarun.model import GLOBAL, FindingStatus, Inventory, Outcome, Place, Setting
from piarun.providers.kubernetes.capabilities import ApiResource
from piarun.providers.kubernetes.normalize import normalize
from piarun.providers.kubernetes.projection import ListRequest
from piarun.rules.kubernetes.cluster import cluster_rules
from piarun.rules.kubernetes.cluster_profile import (
    AdmissionRequest, ClusterProfile, NamespacePolicy, ReleaseLine, RequiredValidation, SkewPolicy,
    ValidatingPolicy, VersionCatalogue, VersionPolicy,
)


ACCOUNT = Place('kubernetes', 'synthetic-cluster-policy')
ADMISSION = replace(ACCOUNT, service='admission', region=GLOBAL)
CLUSTER = replace(ACCOUNT, service='cluster', region=GLOBAL)
ADMISSION_GROUP = 'admissionregistration.k8s.io'
AS_OF = date(2026, 12, 29)
TARGET = RequiredValidation('guard-pods', AdmissionRequest('team-a', '', 'v1', 'pods', 'CREATE'))
CATALOGUE = VersionCatalogue('upstream', date(2026, 12, 1), date(2027, 1, 15), (
    ReleaseLine(36, 8, date(2027, 6, 28)), ReleaseLine(37, 4, date(2027, 10, 28)),
), complete=True)
PROFILE = ClusterProfile('cluster-v1.1-test', AS_OF, NamespacePolicy(
    frozenset({'team-a'}), 'restricted', frozenset({'team-a'}), frozenset({37}),
), ValidatingPolicy((TARGET,)), VersionPolicy(CATALOGUE, CATALOGUE, SkewPolicy(3, (36, 37)), nodes_visible=True))


def projected(resource, name, **fields):
    group = ADMISSION_GROUP if resource.startswith('validatingadmissionpolic') else ''
    labels = fields.pop('labels', None)
    coverage = fields.pop('label_coverage', 'all')
    meta = {'name': name, 'uid': f'uid-{name}'}
    if labels is not None:
        meta['labels'] = labels
    place = CLUSTER if resource == 'nodes' else ADMISSION
    return normalize(place, ListRequest(ApiResource(group, resource), None), {'metadata': meta, **fields}, coverage)


def namespace(name='team-a', **settings):
    labels = {f'pod-security.kubernetes.io/{field}': value for field, value in settings.items()}
    return projected('namespaces', name, labels=labels)


RULE = {'apiGroups': [''], 'apiVersions': ['v1'], 'resources': ['pods'], 'operations': ['CREATE'], 'scope': 'Namespaced'}
MATCH = {'matchPolicy': 'Exact', 'resourceRules': [RULE]}


def validation(name='guard-pods', **fields):
    return projected('validatingadmissionpolicies', name, spec={
        'matchConstraints': MATCH, 'failurePolicy': 'Fail', **fields,
    })


def binding(name='deny', **fields):
    return projected('validatingadmissionpolicybindings', name, spec={
        'policyName': 'guard-pods', 'validationActions': ['Deny'], **fields,
    })


def node(version, *, name='worker'):
    return projected('nodes', name, status={'nodeInfo': {'kubeletVersion': version}})


def assess(control, resources=(), *, profile=PROFILE, version='v1.37.4', complete=True):
    settings = ((Setting(CLUSTER, ('serverVersion',), version),) if version is not None else ())
    if complete:
        settings += (Setting(CLUSTER, ('verifiedLists', 'nodes'), True),
                     Setting(ADMISSION, ('verifiedLists', 'validatingadmissionpolicies'), True),
                     Setting(ADMISSION, ('verifiedLists', 'validatingadmissionpolicybindings'), True))
    inventory = Inventory.of((*resources, *settings))
    rule, = (rule for rule in cluster_rules(profile) if rule.id == f'KSPM-{control}')
    finding, = AssessmentEngine().evaluate(ACCOUNT, inventory, [rule])
    return finding


@pytest.mark.parametrize(('control', 'secure', 'insecure', 'unreadable', 'excluded'), (
    ('AD-01', (namespace(enforce='restricted'),), (namespace(audit='restricted', warn='restricted'),),
     (replace(namespace(enforce='restricted'), properties={'projectionComplete': False}),), (namespace('other'),)),
    ('AD-02', (validation(), binding()), (validation(), binding(validationActions=['Warn']),),
     (validation(matchConditionsPresent=True), binding()), ()),
    ('AD-03', (namespace(enforce='restricted', **{'enforce-version': 'v1.37'}),),
     (namespace(enforce='restricted', **{'enforce-version': 'latest'}),),
     (replace(namespace(enforce='restricted'), properties={'projectionComplete': False}),), (namespace('other'),)),
    ('AD-04', (validation(), binding()), (validation(failurePolicy='Ignore'), binding()),
     (validation(), binding(validationActions=['Audit']),), ()),
    ('CL-02', (node('v1.36.8'),), (node('v1.36.7'),), (node('unverified'),), ()),
    ('CL-03', (node('v1.36.8'),), (node('v1.37.4'),), (node('unverified'),), ()),
))
def test_resource_controls_have_four_outcomes_with_scoped_evidence(control, secure, insecure, unreadable, excluded):
    profile = replace(PROFILE, validating=ValidatingPolicy(()), versions=replace(PROFILE.versions, include_nodes=False))
    cases = (
        (secure, PROFILE, Outcome.SECURE, FindingStatus.SECURE, 0),
        (insecure, PROFILE, Outcome.INSECURE, FindingStatus.FLAGGED, 1),
        (unreadable, PROFILE, Outcome.UNKNOWN, FindingStatus.INCOMPLETE, 0),
        (excluded, profile, Outcome.NOT_APPLICABLE, FindingStatus.NOT_APPLICABLE, 0),
    )
    for parts, current, outcome, status, flagged in cases:
        finding = assess(control, parts, profile=current)
        checked, = finding.items
        assert finding.rule_id == f'KSPM-{control}' and finding.status is status and finding.level.value == 'warning'
        assert finding.numbers.checked == 1 and finding.numbers.flagged == flagged
        assert checked.outcome is outcome and checked.evidence.values['profile'] == current.revision
        if parts:
            assert checked.resource == parts[0].ref
            if outcome in (Outcome.SECURE, Outcome.INSECURE):
                assert checked.evidence.values['uid'] == parts[0].properties['uid']


def test_control_plane_version_four_outcomes_and_hidden_configuration():
    skipped = replace(PROFILE, versions=replace(PROFILE.versions, include_server=False))
    cases = (('v1.37.4', PROFILE, Outcome.SECURE), ('v1.37.3', PROFILE, Outcome.INSECURE),
             (None, PROFILE, Outcome.UNKNOWN), ('v1.37.4', skipped, Outcome.NOT_APPLICABLE))
    for version, profile, expected in cases:
        finding = assess('CL-01', version=version, profile=profile)
        checked, = finding.items
        assert checked.resource == CLUSTER and checked.setting == 'serverVersion' and checked.outcome is expected
        assert checked.evidence.values['hiddenControlPlaneSettings'] == 'unknown'
        assert finding.numbers.flagged == int(expected is Outcome.INSECURE)
