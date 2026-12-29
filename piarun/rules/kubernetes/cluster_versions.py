"""Evaluate projected server and kubelet versions against explicit vendor policy."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re

from piarun.model import Inventory, Place, Resource
from piarun.rules.kubernetes.cluster_evidence import NODE, require_complete, server_version, verified_list
from piarun.rules.kubernetes.cluster_profile import ClusterProfile, ReleaseLine, SkewPolicy, VersionCatalogue, VersionPolicy
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, decision, document, inapplicable, unknown


_VERSION = re.compile(r'v1\.(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,5})([-+][A-Za-z0-9.+-]{1,96})?')
_GKE = re.compile(r'-gke\.([0-9]{1,12})')
_EKS = re.compile(r'-eks-[a-f0-9]{1,64}')


@dataclass(frozen=True, slots=True)
class KubernetesVersion:
    minor: int
    patch: int
    suffix: str
    build: int | None = None


def _match(raw: object):
    return _VERSION.fullmatch(raw) if type(raw) is str and len(raw) <= 128 else None


def parse_version(raw: object, platform: str) -> KubernetesVersion | None:
    match = _match(raw)
    if match is None:
        return None
    minor, patch, suffix = int(match[1]), int(match[2]), match[3] or ''
    if platform in ('upstream', 'aks') and not suffix or platform == 'eks' and _EKS.fullmatch(suffix):
        return KubernetesVersion(minor, patch, suffix)
    build = _GKE.fullmatch(suffix) if platform == 'gke' else None
    return KubernetesVersion(minor, patch, suffix, int(build[1])) if build else None


def _version_evidence(raw: object) -> object:
    return raw if _match(raw) is not None else ABSENT


def _floor_status(version: KubernetesVersion, rule: ReleaseLine) -> bool | None:
    if rule.approved_builds is not None and version.suffix not in rule.approved_builds:
        return False
    if version.patch != rule.minimum_patch:
        return version.patch > rule.minimum_patch
    if rule.minimum_gke_build is not None:
        if version.build is None:
            return None
        if version.build < rule.minimum_gke_build:
            return False
    return True


def patch_status(raw: object, catalogue: VersionCatalogue | None, assessment_date: date) -> Decision:
    evidence = {'observedVersion': _version_evidence(raw), 'assessmentDate': assessment_date.isoformat()}
    if catalogue is None:
        return unknown('VersionCatalogueUnavailable', **evidence)
    evidence.update(platform=catalogue.platform, policyVerifiedOn=catalogue.verified_on.isoformat(),
                    policyValidUntil=catalogue.valid_until.isoformat())
    if not catalogue.verified_on <= assessment_date <= catalogue.valid_until:
        return unknown('VersionCatalogueOutsideValidity', **evidence)
    version = parse_version(raw, catalogue.platform)
    if version is None:
        return unknown('VersionOutsideVerifiedParser', **evidence)
    rules = [line for line in catalogue.releases if line.minor == version.minor]
    if not rules and catalogue.complete:
        return decision(False, reason='VersionOutsideApprovedTrack', **evidence)
    if len(rules) != 1:
        return unknown('ReleaseLineUnavailable', **evidence)
    rule, = rules
    evidence.update(lastSupported=rule.last_supported.isoformat(), minimumPatch=rule.minimum_patch,
                    minimumGKEBuild=rule.minimum_gke_build, approvedBuilds=tuple(sorted(rule.approved_builds or ())))
    if assessment_date > rule.last_supported:
        return decision(False, reason='ReleaseSupportExpired', **evidence)
    approved = _floor_status(version, rule)
    if approved is None:
        return unknown('VendorBuildComparisonUnavailable', **evidence)
    return decision(approved, reason='PatchMeetsPolicy' if approved else 'PatchBelowPolicy', **evidence)


def control_plane(subject: Place, inventory: Inventory, profile: ClusterProfile) -> Decision:
    if not profile.versions.include_server:
        return inapplicable('ControlPlaneOutsideVersionPolicy', hiddenControlPlaneSettings='unknown')
    result = patch_status(server_version(subject, inventory), profile.versions.server, profile.assessment_date)
    return Decision(result.outcome, {**result.values, 'hiddenControlPlaneSettings': 'unknown'})


def _node_version(resource: Resource) -> object:
    require_complete(resource)
    status = document(resource.properties.get('status', ABSENT), optional=False)
    info = document(status.get('nodeInfo', ABSENT), optional=False)
    return info.get('kubeletVersion', ABSENT)


def _node_inventory(subject: Place, inventory: Inventory, policy: VersionPolicy) -> Decision | None:
    if not policy.include_nodes:
        return inapplicable('NodesOutsideVersionPolicy')
    if policy.nodes_visible is not True:
        return unknown('NodeInventoryVisibilityUnverified')
    if not verified_list(subject, inventory, NODE):
        return unknown('NodeListIncomplete')
    return None


def node_patch(subject: Resource | Place, inventory: Inventory, profile: ClusterProfile) -> Decision | None:
    if isinstance(subject, Place):
        return _node_inventory(subject, inventory, profile.versions)
    if not profile.versions.include_nodes:
        return None
    return patch_status(_node_version(subject), profile.versions.nodes, profile.assessment_date)


def _skew_status(node: KubernetesVersion, server: KubernetesVersion, policy: SkewPolicy, **evidence) -> Decision:
    maximum = min(policy.max_older_minors, 2 if node.minor < 25 else 3)
    observed_skew = server.minor - node.minor
    known_range = policy.server_minors
    if known_range is not None and not known_range[0] <= server.minor <= known_range[1]:
        return unknown('ObservedServerOutsideVerifiedRange', serverMinors=known_range, **evidence)
    if not 0 <= observed_skew <= maximum:
        return decision(False, reason='ObservedSkewOutsidePolicy', maxOlderMinors=maximum, **evidence)
    if known_range is None:
        return unknown('ControlPlaneRangeUnverified', maxOlderMinors=maximum, **evidence)
    oldest, newest = known_range
    return decision(newest - maximum <= node.minor <= oldest, serverMinors=known_range, maxOlderMinors=maximum, **evidence)


def node_skew(subject: Resource | Place, inventory: Inventory, policy: VersionPolicy) -> Decision | None:
    if isinstance(subject, Place):
        return _node_inventory(subject, inventory, policy)
    if not policy.include_nodes:
        return None
    raw_node, raw_server = _node_version(subject), server_version(subject.ref.place, inventory)
    evidence = {'kubeletVersion': _version_evidence(raw_node), 'serverVersion': _version_evidence(raw_server)}
    if policy.skew is None or policy.nodes is None or policy.server is None:
        return unknown('VersionSkewPolicyUnavailable', **evidence)
    node, server = parse_version(raw_node, policy.nodes.platform), parse_version(raw_server, policy.server.platform)
    if node is None or server is None:
        return unknown('VersionSkewEvidenceUnavailable', **evidence)
    return _skew_status(node, server, policy.skew, **evidence)
