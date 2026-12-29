"""Discovery records for Kubernetes API resources in the approved collection scope."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import NamedTuple

from piarun.model import Gap, GapStatus, Place


class ApiResource(NamedTuple):
    group: str  # The core API group is the empty string.
    name: str


class Scope(str, Enum):
    NAMESPACED = 'Namespaced'
    CLUSTER = 'Cluster'


class CapabilityState(str, Enum):
    AVAILABLE = 'available'
    ABSENT = 'absent'
    UNSUPPORTED = 'unsupported'
    DENIED = 'denied'
    FAILED = 'failed'


_GAPS = {
    CapabilityState.ABSENT: GapStatus.UNSUPPORTED,
    CapabilityState.UNSUPPORTED: GapStatus.UNSUPPORTED,
    CapabilityState.DENIED: GapStatus.DENIED,
    CapabilityState.FAILED: GapStatus.FAILED,
}


@dataclass(frozen=True, slots=True)
class Capability:
    """An API advertisement and its evidence status, independent of collection authorization."""

    state: CapabilityState
    reason: str
    operation: str
    version: str | None = None
    scope: Scope | None = None
    verbs: frozenset[str] = frozenset()

    def gap(self, place: Place, *, optional: bool = False) -> Gap | None:
        """Convert unavailable evidence to a gap. Only verified absence can qualify as optional."""
        if self.state is CapabilityState.AVAILABLE or (optional and self.state is CapabilityState.ABSENT):
            return None
        return Gap(place, _GAPS[self.state], self.reason, self.operation)


_NAMESPACED = Scope.NAMESPACED
_CLUSTER = Scope.CLUSTER
# Stable v1 resources covered by the approved permissions matrix. Discovery grants no resource access.
RESOURCE_SCOPES = MappingProxyType({
    ApiResource('', 'namespaces'): _CLUSTER,
    ApiResource('', 'nodes'): _CLUSTER,
    ApiResource('', 'persistentvolumes'): _CLUSTER,
    ApiResource('', 'persistentvolumeclaims'): _NAMESPACED,
    ApiResource('', 'pods'): _NAMESPACED,
    ApiResource('', 'serviceaccounts'): _NAMESPACED,
    ApiResource('', 'services'): _NAMESPACED,
    ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicies'): _CLUSTER,
    ApiResource('admissionregistration.k8s.io', 'validatingadmissionpolicybindings'): _CLUSTER,
    ApiResource('apps', 'daemonsets'): _NAMESPACED,
    ApiResource('apps', 'deployments'): _NAMESPACED,
    ApiResource('apps', 'statefulsets'): _NAMESPACED,
    ApiResource('batch', 'cronjobs'): _NAMESPACED,
    ApiResource('batch', 'jobs'): _NAMESPACED,
    ApiResource('networking.k8s.io', 'ingresses'): _NAMESPACED,
    ApiResource('networking.k8s.io', 'networkpolicies'): _NAMESPACED,
    ApiResource('rbac.authorization.k8s.io', 'clusterrolebindings'): _CLUSTER,
    ApiResource('rbac.authorization.k8s.io', 'clusterroles'): _CLUSTER,
    ApiResource('rbac.authorization.k8s.io', 'rolebindings'): _NAMESPACED,
    ApiResource('rbac.authorization.k8s.io', 'roles'): _NAMESPACED,
    ApiResource('storage.k8s.io', 'storageclasses'): _CLUSTER,
})
