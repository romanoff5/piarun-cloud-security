"""Explicit scope and approvals for projected Secret references and storage declarations."""

from __future__ import annotations

from dataclasses import dataclass

from piarun.rules.kubernetes.identity_profile import WorkloadIdentity
from piarun.rules.kubernetes.network_profile import NamespacedName


@dataclass(frozen=True, slots=True)
class AllKeysApproval:
    workload: WorkloadIdentity
    location: str  # Container category or volumes.
    owner: str     # Container or volume name.
    secret: str


@dataclass(frozen=True, slots=True)
class KeySelectionPolicy:
    namespaces: frozenset[str] | None = None
    approvals: frozenset[AllKeysApproval] = frozenset()


@dataclass(frozen=True, slots=True)
class VolumeSourcePolicy:
    namespaces: frozenset[str] | None = None
    allowed_types: frozenset[str] | None = None


@dataclass(frozen=True, slots=True)
class SinglePodCapability:
    """An independently verified CSI capability for this PV instance."""

    volume: str
    uid: str


@dataclass(frozen=True, slots=True)
class ClaimPolicy:
    retention: frozenset[NamespacedName] | None = None
    trusted_backing: frozenset[NamespacedName] | None = None
    single_pod: frozenset[NamespacedName] | None = None
    single_pod_csi: frozenset[SinglePodCapability] = frozenset()


@dataclass(frozen=True, slots=True)
class StorageProfile:
    """An explicit namespace and claim policy for one scan. None is unavailable policy input."""

    revision: str
    environment: KeySelectionPolicy = KeySelectionPolicy()
    secret_volumes: KeySelectionPolicy = KeySelectionPolicy()
    volume_sources: VolumeSourcePolicy = VolumeSourcePolicy()
    claims: ClaimPolicy = ClaimPolicy()

    def __post_init__(self) -> None:
        if not isinstance(self.revision, str) or not self.revision.strip():
            raise ValueError('Select a named storage policy revision.')
