"""Explicit policy inputs for the v1.2 workload coverage requirements."""

from __future__ import annotations

from dataclasses import dataclass

from piarun.rules.kubernetes.identity_profile import WorkloadIdentity


SUPPORTED_MINORS = frozenset({36, 37})
WORKLOAD_APPROVAL_CONTROLS = frozenset({'KSPM-WI-01', 'KSPM-WI-03', 'KSPM-WI-04', 'KSPM-WI-05', 'KSPM-WI-11'})
HOST_NAMESPACE_FLAGS = ('hostNetwork', 'hostPID', 'hostIPC')


@dataclass(frozen=True, slots=True)
class ImageOrigin:
    """An exact canonical registry (including any port) and an optional repository subtree."""

    registry: str
    repository: str = ''


@dataclass(frozen=True, slots=True)
class WorkloadApproval:
    """One control and exact workload plus its container, volume or host namespace flag."""

    control: str
    workload: WorkloadIdentity
    member: str

    def __post_init__(self) -> None:
        if self.control not in WORKLOAD_APPROVAL_CONTROLS or not self.member or '*' in self.member:
            raise ValueError('Specify an approved workload control and exact member.')
        if self.control == 'KSPM-WI-01' and self.member not in HOST_NAMESPACE_FLAGS:
            raise ValueError('Specify exactly one host namespace flag.')


@dataclass(frozen=True, slots=True)
class WorkloadProfile:
    """Versioned declaration policy. Optional inputs explicitly distinguish unknown or excluded scope."""

    minor: int
    image_origins: tuple[ImageOrigin, ...] | None = None
    default_registry: str | None = None
    host_ports: frozenset[tuple[str, int]] = frozenset()
    seccomp_local: frozenset[str] = frozenset()
    apparmor_local: frozenset[str] = frozenset()
    apparmor: bool | None = True
    selinux: bool | None = True
    pod_budgets: bool | None = False
    approvals: frozenset[WorkloadApproval] = frozenset()

    def __post_init__(self) -> None:
        if type(self.minor) is not int or self.minor not in SUPPORTED_MINORS:
            raise ValueError('Select a Kubernetes 1.36 or 1.37 workload profile.')
