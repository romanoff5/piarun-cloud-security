"""Versioned approvals for Kubernetes identity declarations."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RoleIdentity:
    name: str
    namespace: str | None = None  # None denotes a ClusterRole.


@dataclass(frozen=True, slots=True)
class Principal:
    kind: str
    name: str
    namespace: str | None = None


@dataclass(frozen=True, slots=True)
class BindingGrant:
    binding: str
    namespace: str | None
    role: RoleIdentity
    principal: Principal


DEFAULT_BROAD_IDENTITIES = frozenset({
    Principal('User', 'system:anonymous'),
    Principal('Group', 'system:unauthenticated'),
    Principal('Group', 'system:authenticated'),
    Principal('Group', 'system:serviceaccounts'),
})

DISCOVERY_BINDING_GRANTS = frozenset({
    *(BindingGrant(name, None, RoleIdentity(name), Principal('Group', 'system:authenticated'))
      for name in ('system:basic-user', 'system:discovery', 'system:public-info-viewer')),
    BindingGrant('system:public-info-viewer', None, RoleIdentity('system:public-info-viewer'),
                 Principal('Group', 'system:unauthenticated')),
})


@dataclass(frozen=True, slots=True)
class PolicyRule:
    verbs: frozenset[str]
    api_groups: frozenset[str] = frozenset()
    resources: frozenset[str] = frozenset()
    resource_names: frozenset[str] = frozenset()
    non_resource_urls: frozenset[str] = frozenset()

    def evidence(self) -> dict[str, tuple[str, ...]]:
        return {'verbs': tuple(sorted(self.verbs)), 'apiGroups': tuple(sorted(self.api_groups)),
                'resources': tuple(sorted(self.resources)), 'resourceNames': tuple(sorted(self.resource_names)),
                'nonResourceURLs': tuple(sorted(self.non_resource_urls))}


@dataclass(frozen=True, slots=True)
class RoleApproval:
    role: RoleIdentity
    rule: PolicyRule


@dataclass(frozen=True, slots=True)
class WorkloadIdentity:
    kind: str
    namespace: str
    name: str


@dataclass(frozen=True, slots=True)
class MountApproval:
    workload: WorkloadIdentity
    service_account: str


@dataclass(frozen=True, slots=True)
class ProjectionApproval:
    workload: WorkloadIdentity
    volume: str
    audience_class: str
    max_seconds: int


@dataclass(frozen=True, slots=True)
class RolePolicy:
    wildcard: frozenset[RoleApproval] | None = None
    credentials: frozenset[RoleApproval] | None = None
    delegation: frozenset[RoleApproval] | None = None


@dataclass(frozen=True, slots=True)
class BindingPolicy:
    administrative: frozenset[BindingGrant] | None = None
    administrative_roles: frozenset[RoleIdentity] = frozenset()
    broad_groups: frozenset[str] | None = frozenset()
    group_grants: frozenset[BindingGrant] = frozenset()
    broad_identities: frozenset[Principal] | None = DEFAULT_BROAD_IDENTITIES


@dataclass(frozen=True, slots=True)
class TokenPolicy:
    automatic: frozenset[MountApproval] | None = None
    projections: frozenset[ProjectionApproval] | None = None


@dataclass(frozen=True, slots=True)
class IdentityProfile:
    """None means a missing policy input. An empty approval set approves no matching grant."""

    revision: str
    roles: RolePolicy = RolePolicy()
    bindings: BindingPolicy = BindingPolicy()
    tokens: TokenPolicy = TokenPolicy()
    excluded_namespaces: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.revision, str) or not self.revision.strip():
            raise ValueError('Select a named identity policy revision.')
