"""Dated platform versions and incomplete or mixed control-plane coverage."""

from dataclasses import replace
from datetime import date

import pytest

from piarun.model import FindingStatus, Gap, GapStatus, Outcome
from piarun.rules.kubernetes.cluster_profile import SkewPolicy
from tests.test_pci_10a_cluster import CATALOGUE, CLUSTER, PROFILE, assess, node


@pytest.mark.parametrize(('platform', 'raw', 'status'), (
    ('upstream', 'v1.37.4-rc.2', FindingStatus.INCOMPLETE),
    ('upstream', 'v1.37.11', FindingStatus.SECURE),
    ('eks', 'v1.37.4-eks-ab123cd', FindingStatus.SECURE),
    ('eks', 'v1.37.4-gke.2100', FindingStatus.INCOMPLETE),
    ('gke', 'v1.37.4-gke.10000', FindingStatus.SECURE),
    ('aks', 'v1.37.3', FindingStatus.FLAGGED),
))
def test_vendor_parsing_never_compares_an_unknown_build_as_upstream(platform, raw, status):
    track = replace(CATALOGUE, platform=platform)
    profile = replace(PROFILE, versions=replace(PROFILE.versions, server=track, nodes=track))
    assert assess('CL-01', version=raw, profile=profile).status is status
    assert assess('CL-02', [node(raw)], profile=profile).status is status


def test_gke_numeric_build_floor_and_eks_explicit_build_approval():
    gke_line = replace(CATALOGUE.releases[1], minimum_gke_build=10000)
    gke = replace(CATALOGUE, platform='gke', releases=(gke_line,))
    profile = replace(PROFILE, versions=replace(PROFILE.versions, server=gke))
    assert assess('CL-01', version='v1.37.4-gke.9999', profile=profile).status is FindingStatus.FLAGGED
    assert assess('CL-01', version='v1.37.4-gke.10001', profile=profile).status is FindingStatus.SECURE
    eks_line = replace(CATALOGUE.releases[1], approved_builds=frozenset({'-eks-ab1'}))
    eks = replace(CATALOGUE, platform='eks', releases=(eks_line,))
    profile = replace(PROFILE, versions=replace(PROFILE.versions, server=eks))
    assert assess('CL-01', version='v1.37.4-eks-ab1', profile=profile).status is FindingStatus.SECURE
    assert assess('CL-01', version='v1.37.5-eks-ab2', profile=profile).status is FindingStatus.FLAGGED


def test_version_assessment_uses_dated_catalogue_and_does_not_infer_support_from_sdk_range():
    stale = replace(PROFILE, assessment_date=date(2027, 1, 16))
    assert assess('CL-01', profile=stale).items[0].evidence.values['reason'] == 'VersionCatalogueOutsideValidity'
    expired = replace(CATALOGUE.releases[1], last_supported=date(2026, 12, 27))
    track = replace(CATALOGUE, complete=False, releases=(expired,))
    profile = replace(PROFILE, versions=replace(PROFILE.versions, server=track))
    assert assess('CL-01', profile=profile).flagged[0].evidence.values['reason'] == 'ReleaseSupportExpired'
    assert assess('CL-01', version='v1.36.8', profile=profile).status is FindingStatus.INCOMPLETE
    assert assess('CL-01', version='v1.35.12').flagged[0].evidence.values['reason'] == 'VersionOutsideApprovedTrack'


def test_skew_requires_complete_control_plane_range_for_a_positive_claim():
    profile = replace(PROFILE, versions=replace(PROFILE.versions, skew=SkewPolicy(3)))
    uncertain = assess('CL-03', [node('v1.36.8')], profile=profile)
    assert uncertain.items[0].evidence.values['reason'] == 'ControlPlaneRangeUnverified'
    known_bad = assess('CL-03', [node('v1.38.0')], profile=profile)
    assert known_bad.flagged[0].evidence.values['reason'] == 'ObservedSkewOutsidePolicy'
    mixed = assess('CL-03', [node('v1.37.4')])
    assert mixed.flagged[0].evidence.values['serverMinors'] == (36, 37)
    conflicting = assess('CL-03', [node('v1.36.8')], version='v1.38.0')
    assert conflicting.items[0].evidence.values['reason'] == 'ObservedServerOutsideVerifiedRange'


def test_empty_node_list_is_applicable_only_when_visibility_is_known_and_observed():
    for control in ('CL-02', 'CL-03'):
        assert assess(control).status is FindingStatus.NOT_APPLICABLE
        hidden = replace(PROFILE, versions=replace(PROFILE.versions, nodes_visible=False))
        assert assess(control, profile=hidden).items[0].evidence.values['reason'] == 'NodeInventoryVisibilityUnverified'
        assert assess(control, complete=False).items[0].evidence.values['reason'] == 'NodeListIncomplete'
        denied = Gap(CLUSTER, GapStatus.DENIED, 'ListDenied', '/api/v1/nodes')
        assert assess(control, [denied]).status is FindingStatus.INCOMPLETE
    partial = assess('CL-02', [node('v1.37.3')], complete=False)
    assert partial.status is FindingStatus.FLAGGED and partial.lacks_data
    assert {item.outcome for item in partial.items} == {Outcome.INSECURE, Outcome.UNKNOWN}
