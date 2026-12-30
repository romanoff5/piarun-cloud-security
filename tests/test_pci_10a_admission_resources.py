"""Resource patterns of admission rules, with results written by hand from the Kubernetes v1.37.4 API server matcher."""

from dataclasses import replace

import pytest

from piarun.model import FindingStatus
from piarun.rules.kubernetes.cluster_profile import RequiredValidation
from tests.test_pci_10a_cluster import MATCH, PROFILE, RULE, TARGET, assess, binding, validation


# Pattern, matches a request for pods, matches a request for pods/status.
PATTERNS = (
    ('pods', True, False),
    ('pods/*', True, True),
    ('pods/status', False, True),
    ('*', True, False),
    ('*/*', True, True),
    ('*/status', False, True),
)


def rules(pattern):
    return [{**RULE, 'resources': [pattern], 'operations': ['*']}]


def requiring(resource):
    request = replace(TARGET.request, resource=resource, operation='UPDATE')
    return replace(PROFILE, validating=replace(PROFILE.validating, targets=(RequiredValidation(TARGET.policy, request),)))


def excluded_in(place, pattern):
    if place == 'policy':
        return validation(matchConstraints={**MATCH, 'excludeResourceRules': rules(pattern)}), binding()
    return validation(), binding(matchResources={'matchPolicy': 'Exact', 'excludeResourceRules': rules(pattern)})


@pytest.mark.parametrize(('pattern', 'base', 'subresource'), PATTERNS, ids=[row[0] for row in PATTERNS])
def test_included_pattern_covers_exactly_the_requests_of_the_api_server(pattern, base, subresource):
    policy = validation(matchConstraints={**MATCH, 'resourceRules': rules(pattern)})
    for resource, matched in (('pods', base), ('pods/status', subresource)):
        finding = assess('AD-02', [policy, binding()], profile=requiring(resource))
        assert finding.status is (FindingStatus.SECURE if matched else FindingStatus.FLAGGED), resource


@pytest.mark.parametrize(('place', 'reason'), (
    ('policy', 'PolicyDoesNotCoverRequest'), ('binding', 'NoCoveringDenyBinding'),
))
def test_excluded_subresource_wildcard_also_removes_the_pod_from_the_scope(place, reason):
    finding = assess('AD-02', excluded_in(place, 'pods/*'))
    assert finding.status is FindingStatus.FLAGGED and not finding.lacks_data
    violation, = finding.flagged[0].evidence.values['violations']
    assert violation['reason'] == reason and violation['request']['resource'] == 'pods'


@pytest.mark.parametrize('place', ('policy', 'binding'))
def test_failure_handling_of_an_excluded_pod_is_never_secure(place):
    """AD-04 has no covering binding to judge. The result is the one of an exclusion that names pods."""
    wildcard, exact = (assess('AD-04', excluded_in(place, pattern)) for pattern in ('pods/*', 'pods'))
    assert wildcard.status is exact.status is FindingStatus.INCOMPLETE
    unresolved, = wildcard.items[0].evidence.values['unresolved']
    assert unresolved['reason'] == 'FailClosedBindingEvidenceUnavailable'


def test_included_subresource_wildcard_covers_the_pod_in_policy_and_binding():
    included = {'matchPolicy': 'Exact', 'resourceRules': rules('pods/*')}
    for parts in ((validation(matchConstraints=included), binding()), (validation(), binding(matchResources=included))):
        assert assess('AD-02', parts).status is FindingStatus.SECURE
        assert assess('AD-04', parts).status is FindingStatus.SECURE


@pytest.mark.parametrize('place', ('policy', 'binding'))
@pytest.mark.parametrize('pattern', ('pods/status', '*/status'))
def test_excluded_single_subresource_leaves_the_pod_protected(place, pattern):
    for control in ('AD-02', 'AD-04'):
        assert assess(control, excluded_in(place, pattern)).status is FindingStatus.SECURE
