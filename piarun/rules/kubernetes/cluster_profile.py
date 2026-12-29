"""Explicit version-catalogue, namespace and admission scope inputs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal


@dataclass(frozen=True, slots=True)
class NamespacePolicy:
    enforce_namespaces: frozenset[str] | None = None
    minimum_level: Literal['privileged', 'baseline', 'restricted'] | None = None
    pinned_namespaces: frozenset[str] | None = None
    approved_minors: frozenset[int] | None = None


@dataclass(frozen=True, slots=True)
class AdmissionRequest:
    """One required namespace and API operation on the stated resource or subresource."""

    namespace: str
    group: str
    version: str
    resource: str
    operation: Literal['CREATE', 'UPDATE', 'DELETE', 'CONNECT']


@dataclass(frozen=True, slots=True)
class RequiredValidation:
    policy: str
    request: AdmissionRequest


@dataclass(frozen=True, slots=True)
class ParameterKind:
    api_version: str
    kind: str
    namespaced: bool


@dataclass(frozen=True, slots=True)
class ValidatingPolicy:
    targets: tuple[RequiredValidation, ...] | None = None
    parameter_kinds: tuple[ParameterKind, ...] = ()


@dataclass(frozen=True, slots=True)
class ReleaseLine:
    minor: int
    minimum_patch: int
    last_supported: date
    minimum_gke_build: int | None = None
    approved_builds: frozenset[str] | None = None


@dataclass(frozen=True, slots=True)
class VersionCatalogue:
    platform: Literal['upstream', 'eks', 'aks', 'gke']
    verified_on: date
    valid_until: date
    releases: tuple[ReleaseLine, ...]
    complete: bool = False


@dataclass(frozen=True, slots=True)
class SkewPolicy:
    max_older_minors: int
    server_minors: tuple[int, int] | None = None

    def __post_init__(self) -> None:
        if type(self.max_older_minors) is not int or not 0 <= self.max_older_minors <= 3:
            raise ValueError('Set a supported kubelet skew limit of zero to three minors.')
        if self.server_minors is not None and not 0 <= self.server_minors[0] <= self.server_minors[1]:
            raise ValueError('Provide an ordered observed control-plane minor range.')


@dataclass(frozen=True, slots=True)
class VersionPolicy:
    server: VersionCatalogue | None = None
    nodes: VersionCatalogue | None = None
    skew: SkewPolicy | None = None
    nodes_visible: bool | None = None
    include_server: bool = True
    include_nodes: bool = True


@dataclass(frozen=True, slots=True)
class ClusterProfile:
    """Profile for the selected cluster. None denotes unavailable policy or capability evidence."""

    revision: str
    assessment_date: date
    namespaces: NamespacePolicy = NamespacePolicy()
    validating: ValidatingPolicy = ValidatingPolicy()
    versions: VersionPolicy = VersionPolicy()

    def __post_init__(self) -> None:
        if not isinstance(self.revision, str) or not self.revision.strip():
            raise ValueError('Select a named cluster policy revision.')
