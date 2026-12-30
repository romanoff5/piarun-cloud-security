"""Explicit policy inputs for reviewing projected network declarations."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network
from typing import Literal

from piarun.model.values import freeze


IPNetwork = IPv4Network | IPv6Network
IPAddress = IPv4Address | IPv6Address
Direction = Literal['Ingress', 'Egress']


@dataclass(frozen=True, slots=True)
class NamespacedName:
    namespace: str
    name: str


@dataclass(frozen=True, slots=True)
class ExposureApproval:
    service: NamespacedName
    mechanism: Literal['NodePort', 'LoadBalancer']


@dataclass(frozen=True, slots=True)
class ExternalAddressApproval:
    service: NamespacedName
    address: IPAddress


@dataclass(frozen=True, slots=True)
class LoadBalancerRanges:
    service: NamespacedName
    controller_class: str | None
    ranges: tuple[IPNetwork, ...]


@dataclass(frozen=True, slots=True)
class LoadBalancerClassRanges:
    controller_class: str | None
    ranges: tuple[IPNetwork, ...]


@dataclass(frozen=True, slots=True)
class ServicePolicy:
    exposure: frozenset[ExposureApproval] | None = None
    external_addresses: frozenset[ExternalAddressApproval] | None = None
    external_ips_served: bool | None = None
    load_balancer_ranges: tuple[LoadBalancerRanges, ...] | None = None
    load_balancer_defaults: tuple[LoadBalancerClassRanges, ...] = ()

    def __post_init__(self) -> None:
        scoped = self.load_balancer_ranges or ()
        if len({(rule.service, rule.controller_class) for rule in scoped}) != len(scoped):
            raise ValueError('Duplicate load balancer Service range policy.')
        if len({rule.controller_class for rule in self.load_balancer_defaults}) != len(self.load_balancer_defaults):
            raise ValueError('Duplicate load balancer class range policy.')


@dataclass(frozen=True, slots=True)
class IngressPolicy:
    classes: frozenset[str | None] | None = None
    wildcard_hosts: bool | None = None
    hostless: Literal['named-default', 'exclude'] | None = None
    secrets: frozenset[NamespacedName] | None = None


@dataclass(frozen=True, slots=True)
class BroadRuleApproval:
    policy: NamespacedName
    direction: Direction
    rule: Mapping

    def __post_init__(self) -> None:
        object.__setattr__(self, 'rule', freeze(self.rule))


@dataclass(frozen=True, slots=True)
class NetworkPolicyProfile:
    protected_namespaces: frozenset[str] | None = None
    namespace_labels: Mapping[str, str] | None = None
    supported_directions: frozenset[Direction] | None = None
    peer_ranges: tuple[IPNetwork, ...] | None = None
    broad_approvals: frozenset[BroadRuleApproval] = frozenset()

    def __post_init__(self) -> None:
        object.__setattr__(self, 'namespace_labels', freeze(self.namespace_labels))


@dataclass(frozen=True, slots=True)
class NetworkProfile:
    """Explicit per-cluster policy. Missing inputs remain unknown when needed for a decision."""

    revision: str
    services: ServicePolicy = ServicePolicy()
    ingress: IngressPolicy = IngressPolicy()
    policies: NetworkPolicyProfile = NetworkPolicyProfile()
    excluded_namespaces: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.revision, str) or not self.revision.strip():
            raise ValueError('Select a named network policy revision.')
