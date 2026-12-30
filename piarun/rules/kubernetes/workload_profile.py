"""Explicit policy inputs for the v1.2 workload coverage requirements."""

from __future__ import annotations

from dataclasses import dataclass


SUPPORTED_MINORS = frozenset({36, 37})


@dataclass(frozen=True, slots=True)
class ImageOrigin:
    """An exact canonical registry (including any port) and an optional repository subtree."""

    registry: str
    repository: str = ''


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

    def __post_init__(self) -> None:
        if type(self.minor) is not int or self.minor not in SUPPORTED_MINORS:
            raise ValueError('Select a Kubernetes 1.36 or 1.37 workload profile.')
