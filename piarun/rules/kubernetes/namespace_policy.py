"""Evaluate explicit Pod Security Admission declarations on a Namespace."""

from __future__ import annotations

from piarun.model import Resource
from piarun.rules.kubernetes.cluster_evidence import require_complete
from piarun.rules.kubernetes.cluster_profile import NamespacePolicy
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, decision, inapplicable, unknown
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_PREFIX = 'pod-security.kubernetes.io/'
_LEVEL = {'privileged': 0, 'baseline': 1, 'restricted': 2}


def _observed(resource: Resource) -> dict:
    require_complete(resource)
    labels = resource.tags or {}
    return {'enforce': labels.get(f'{_PREFIX}enforce', ABSENT),
            'enforceVersion': labels.get(f'{_PREFIX}enforce-version', ABSENT),
            'effectiveAdmission': 'unknown', 'namespace': resource.ref.id}


def enforcement_level(resource: Resource, policy: NamespacePolicy) -> Decision:
    if policy.enforce_namespaces is None:
        return unknown('EnforcementScopeUnavailable', effectiveAdmission='unknown')
    if resource.ref.id not in policy.enforce_namespaces:
        return inapplicable('NamespaceOutsideEnforcementPolicy', effectiveAdmission='unknown')
    evidence = _observed(resource)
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
    evidence = _observed(resource)
    approved = policy.approved_minors
    if not approved or not approved <= SUPPORTED_MINORS:
        return unknown('PinnedPSAVersionsUnavailable', **evidence)
    pins = tuple(f'v1.{minor}' for minor in sorted(approved))
    return decision(evidence['enforce'] in _LEVEL and evidence['enforceVersion'] in pins,
                    approvedPins=pins, **evidence)
