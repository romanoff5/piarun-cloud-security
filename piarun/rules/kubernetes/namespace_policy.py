"""Evaluate explicit Pod Security Admission declarations on a Namespace."""

from __future__ import annotations

from piarun.model import Resource
from piarun.rules.kubernetes.cluster_evidence import require_complete
from piarun.rules.kubernetes.cluster_profile import NamespacePolicy
from piarun.rules.kubernetes.label_evidence import read_labels
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, decision, inapplicable, unknown
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_PREFIX = 'pod-security.kubernetes.io/'
_ENFORCE = f'{_PREFIX}enforce'
_PIN = f'{_PREFIX}enforce-version'
_LEVEL = {'privileged': 0, 'baseline': 1, 'restricted': 2}


def _observed(resource: Resource) -> tuple[dict, tuple[str, ...]]:
    require_complete(resource)
    labels = read_labels(resource)
    values = {'enforce': labels.values.get(_ENFORCE, ABSENT) if labels.covers(_ENFORCE) else ABSENT,
              'enforceVersion': labels.values.get(_PIN, ABSENT) if labels.covers(_PIN) else ABSENT,
              'effectiveAdmission': 'unknown', 'namespace': resource.ref.id}
    return values, labels.uncovered((_ENFORCE, _PIN))


def enforcement_level(resource: Resource, policy: NamespacePolicy) -> Decision:
    if policy.enforce_namespaces is None:
        return unknown('EnforcementScopeUnavailable', effectiveAdmission='unknown')
    if resource.ref.id not in policy.enforce_namespaces:
        return inapplicable('NamespaceOutsideEnforcementPolicy', effectiveAdmission='unknown')
    evidence, uncovered = _observed(resource)
    if _ENFORCE in uncovered:
        return unknown('LabelCoverageUnavailable', uncoveredLabelKeys=(_ENFORCE,), **evidence)
    required = _LEVEL.get(policy.minimum_level)
    if required is None:
        return unknown('EnforcementLevelPolicyUnavailable', **evidence)
    level = _LEVEL.get(evidence['enforce'], -1)
    return decision(level >= required, requiredLevel=policy.minimum_level, **evidence)


def enforcement_pin(resource: Resource, policy: NamespacePolicy) -> Decision:
    if policy.pinned_namespaces is None:
        return unknown('PinningScopeUnavailable', effectiveAdmission='unknown')
    if resource.ref.id not in policy.pinned_namespaces:
        return inapplicable('NamespaceOutsidePinningPolicy', effectiveAdmission='unknown')
    evidence, uncovered = _observed(resource)
    approved = policy.approved_minors
    if not approved or not approved <= SUPPORTED_MINORS:
        return unknown('PinnedPSAVersionsUnavailable', **evidence)
    pins = tuple(f'v1.{minor}' for minor in sorted(approved))
    evidence['approvedPins'] = pins
    checks = {_ENFORCE: evidence['enforce'] in _LEVEL, _PIN: evidence['enforceVersion'] in pins}
    if not uncovered:
        return decision(all(checks.values()), **evidence)
    if any(not valid for key, valid in checks.items() if key not in uncovered):
        return decision(False, uncoveredLabelKeys=uncovered, unresolved=uncovered, **evidence)
    return unknown('LabelCoverageUnavailable', uncoveredLabelKeys=uncovered, **evidence)
