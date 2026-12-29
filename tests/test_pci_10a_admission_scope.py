"""Validating admission scope, failure handling and projected parameter boundaries."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus, Gap, GapStatus
from piarun.rules.kubernetes.cluster_profile import ParameterKind, RequiredValidation
from tests.test_pci_10a_cluster import ADMISSION, MATCH, PROFILE, RULE, TARGET, assess, binding, projected, validation


def test_policy_and_binding_namespace_selectors_intersect_on_observed_labels():
    policy_match = {**MATCH, 'namespaceSelector': {'matchLabels': {'tier': 'protected'}}}
    binding_match = {'namespaceSelector': {'matchExpressions': [{'key': 'blocked', 'operator': 'DoesNotExist'}]}}
    obs = (validation(matchConstraints=policy_match), binding(matchResources=binding_match))
    namespace = projected('namespaces', 'team-a', labels={'tier': 'protected'})
    wrong_namespace = projected('namespaces', 'team-b', labels={'tier': 'protected'})
    excluded = projected('namespaces', 'team-a', labels={'tier': 'protected', 'blocked': 'yes'})
    result = assess('AD-02', [*obs, namespace])
    assert result.status is FindingStatus.SECURE
    assert result.items[0].evidence.values['targets'][0]['namespaceLabels'] == {'tier': 'protected'}
    undecided = assess('AD-02', [*obs, wrong_namespace])
    assert undecided.status is FindingStatus.INCOMPLETE
    assert undecided.items[0].evidence.values['unresolved'][0]['reason'] == 'PolicyMatchUnresolved'
    finding = assess('AD-02', [*obs, excluded])
    checked = finding.flagged[0].evidence.values['violations'][0]
    assert checked['request']['namespace'] == 'team-a' and checked['bindings'][0]['scopeResult'] == 'OutsideScope'


@pytest.mark.parametrize(('match', 'status'), (
    ({**MATCH, 'excludeResourceRules': [RULE]}, FindingStatus.FLAGGED),
    ({**MATCH, 'excludeResourceRules': [{**RULE, 'resourceNames': ['ignored-pod']}]}, FindingStatus.FLAGGED),
    ({**MATCH, 'resourceRules': [{**RULE, 'resourceNames': ['one-pod']}]}, FindingStatus.FLAGGED),
    ({**MATCH, 'resourceRules': [{**RULE, 'scope': 'Cluster'}]}, FindingStatus.FLAGGED),
    ({**MATCH, 'resourceRules': [{**RULE, 'apiVersions': ['v2']}]}, FindingStatus.FLAGGED),
    ({'matchPolicy': 'Equivalent', 'resourceRules': [{**RULE, 'apiVersions': ['v2']}]}, FindingStatus.INCOMPLETE),
    ({**MATCH, 'objectSelector': {'matchLabels': {'policy': 'selected'}}}, FindingStatus.INCOMPLETE),
    ({**MATCH, 'resourceRules': [{**RULE, 'operations': ['UPDATE']}]}, FindingStatus.FLAGGED),
))
def test_admission_matching_distinguishes_exclusion_and_unresolved_equivalence(match, status):
    finding = assess('AD-02', [validation(matchConstraints=match), binding()])
    assert finding.status is status
    assert finding.items[0].evidence.values['effectiveAdmission'] == 'unknown'


def test_resource_wildcards_distinguish_base_and_subresource_requests():
    request = replace(TARGET.request, resource='pods/status', operation='UPDATE')
    profile = replace(PROFILE, validating=replace(PROFILE.validating, targets=(RequiredValidation(TARGET.policy, request),)))
    for pattern, expected in (('*', FindingStatus.FLAGGED), ('pods/*', FindingStatus.SECURE),
                              ('*/*', FindingStatus.SECURE), ('*/status', FindingStatus.SECURE)):
        scope = {'resourceRules': [{**RULE, 'resources': [pattern], 'operations': ['*']}]}
        assert assess('AD-02', [validation(matchConstraints=scope), binding()], profile=profile).status is expected


def test_complete_absence_and_failed_policy_or_binding_reads_are_distinct():
    p14 = '/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies'
    p15 = '/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicybindings'
    denied_policy = Gap(ADMISSION, GapStatus.DENIED, 'ListDenied', p14)
    denied_binding = Gap(ADMISSION, GapStatus.DENIED, 'ListDenied', p15)
    assert assess('AD-02').flagged[0].evidence.values['reason'] == 'RequiredPolicyAbsent'
    assert assess('AD-02', [denied_policy], complete=False).status is FindingStatus.INCOMPLETE
    assert assess('AD-02', [validation()]).status is FindingStatus.FLAGGED
    assert assess('AD-02', [validation(), denied_binding], complete=False).status is FindingStatus.INCOMPLETE
    fail_open = assess('AD-04', [validation(failurePolicy='Ignore'), denied_binding], complete=False)
    assert fail_open.status is FindingStatus.FLAGGED
    assert assess('AD-04').status is FindingStatus.INCOMPLETE


def test_parameter_scope_and_omission_are_resolved_without_a_parameter_object():
    kind = {'apiVersion': 'policy.example/v1', 'kind': 'Limits'}
    reference = {'name': 'safe-limits', 'parameterNotFoundAction': 'Deny'}
    policy = validation(paramKind=kind)
    scopes = (ParameterKind('policy.example/v1', 'Limits', namespaced=True),)
    profile = replace(PROFILE, validating=replace(PROFILE.validating, parameter_kinds=scopes))
    configured = binding(paramRef=reference)
    result = assess('AD-04', [policy, configured], profile=profile)
    assert result.status is FindingStatus.SECURE
    observed = result.items[0].evidence.values['targets'][0]['bindings'][0]
    assert observed['parameterNamespace'] == 'team-a' and observed['parameterHandling'] == 'Deny'
    fail_open = binding(paramRef={**reference, 'parameterNotFoundAction': 'Allow'})
    assert assess('AD-02', [policy, fail_open], profile=profile).status is FindingStatus.SECURE
    flagged = assess('AD-04', [policy, fail_open], profile=profile)
    assert flagged.flagged[0].evidence.values['violations'][0]['reason'] == 'MissingParameterAllowed'
    assert assess('AD-04', [policy, configured]).status is FindingStatus.INCOMPLETE
    assert assess('AD-02', [policy, binding()], profile=profile).status is FindingStatus.INCOMPLETE


def test_failure_policy_default_requires_a_verified_server_minor():
    policy = projected('validatingadmissionpolicies', TARGET.policy, spec={'matchConstraints': MATCH})
    assert assess('AD-04', [policy, binding()], version='v1.36.8').status is FindingStatus.SECURE
    for version in (None, 'v1.35.8', 'v1.38.0'):
        finding = assess('AD-04', [policy, binding()], version=version)
        assert finding.items[0].evidence.values['reason'] == 'FailurePolicyUnavailable'


def test_confirmed_scope_violation_survives_another_unresolved_expected_request():
    scope = {**MATCH, 'namespaceSelector': {'matchLabels': {'tier': 'app'}}}
    missing_operation = RequiredValidation(TARGET.policy, replace(TARGET.request, operation='UPDATE'))
    profile = replace(PROFILE, validating=replace(PROFILE.validating, targets=(TARGET, missing_operation)))
    finding = assess('AD-02', [validation(matchConstraints=scope), binding()], profile=profile)
    assert finding.status is FindingStatus.FLAGGED and finding.lacks_data
    evidence = finding.flagged[0].evidence.values
    assert evidence['violations'][0]['request']['operation'] == 'UPDATE'
    assert evidence['unresolved'][0]['request']['operation'] == 'CREATE'
    assert finding.gaps[0].reason == 'IncompleteAdmissionEvidence'
