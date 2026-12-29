"""Read projected network objects and compare declared address ranges."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from ipaddress import collapse_addresses, ip_network

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.network_profile import IPNetwork, NamespacedName
from piarun.rules.kubernetes.workload_evidence import (
    ABSENT, Decision, Unobserved, decision, document, field, unknown, workload_namespace,
)


SERVICE = 'core/services'
INGRESS = 'networking.k8s.io/ingresses'
POLICY = 'networking.k8s.io/networkpolicies'
POD = 'core/pods'


def name_of(resource: Resource) -> NamespacedName:
    return NamespacedName(workload_namespace(resource), resource.ref.id)


def spec_of(resource: Resource) -> Mapping:
    if resource.properties.get('projectionComplete', True) is not True:
        raise Unobserved('IncompleteNetworkProjection')
    return document(resource.properties.get('spec', ABSENT), optional=False)


def value_or(record: Mapping, name: str, expected: type, default):
    observed = field(record, name, expected)
    return default if observed is ABSENT else observed


def recorded_version(resource: Resource, inventory: Inventory) -> object:
    return inventory.look_up(replace(resource.ref.place, service='cluster'), 'serverVersion').value


def cidr(value: str) -> IPNetwork:
    if type(value) is not str or '/' not in value or not value.rpartition('/')[2].isascii() or '%' in value:
        raise Unobserved('InvalidCIDR')
    if not value.rpartition('/')[2].isdigit():
        raise Unobserved('InvalidCIDR')
    try:
        return ip_network(value, strict=False)
    except ValueError:
        raise Unobserved('InvalidCIDR') from None


def within_ranges(network: IPNetwork, permitted: tuple[IPNetwork, ...], exclusions: tuple[IPNetwork, ...] = ()) -> bool:
    """Prove that the declared range is covered by the union of approved and excluded networks."""
    covering = (item for item in (*permitted, *exclusions) if item.version == network.version)
    return any(network.subnet_of(item) for item in collapse_addresses(covering))


def declaration(violations: tuple[Mapping, ...], unresolved: tuple[str, ...] = (), **evidence) -> Decision:
    if violations:
        return decision(False, violations=violations, unresolved=tuple(sorted(set(unresolved))), **evidence)
    if unresolved:
        return unknown('IncompleteNetworkEvidence', unresolved=tuple(sorted(set(unresolved))), **evidence)
    return decision(True, **evidence)
