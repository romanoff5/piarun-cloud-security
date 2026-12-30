"""Evaluate Service exposure declarations without inferring cloud reachability."""

from __future__ import annotations

from collections.abc import Mapping
from ipaddress import ip_address

from piarun.model import Inventory, Resource
from piarun.rules.kubernetes.network_evidence import (
    cidr, declaration, name_of, recorded_version, spec_of, value_or, within_ranges,
)
from piarun.rules.kubernetes.network_profile import (
    ExposureApproval, ExternalAddressApproval, IPNetwork, NamespacedName, ServicePolicy,
)
from piarun.rules.kubernetes.workload_evidence import (
    Decision, Unobserved, document, entries, inapplicable, minor_version, unknown,
)
from piarun.rules.kubernetes.workload_profile import SUPPORTED_MINORS


_SERVICE_TYPES = frozenset({'ClusterIP', 'ExternalName', 'NodePort', 'LoadBalancer'})


def _service_type(spec: Mapping) -> str:
    kind = value_or(spec, 'type', str, 'ClusterIP')
    if kind not in _SERVICE_TYPES:
        raise Unobserved('ServiceTypeUnavailable')
    return kind


def _node_ports(spec: Mapping) -> tuple[dict, ...]:
    ports = []
    for data in entries(spec, 'ports'):
        port = document(data, optional=False)
        number = value_or(port, 'nodePort', int, 0)
        if not 0 <= number <= 65535:
            raise Unobserved('InvalidNodePort')
        if number:
            ports.append({'nodePort': number, 'protocol': value_or(port, 'protocol', str, 'TCP')})
    return tuple(ports)


def direct_exposure(resource: Resource, policy: ServicePolicy) -> Decision:
    if policy.exposure is None:
        return unknown('ServiceExposurePolicyUnavailable')
    spec, target = spec_of(resource), name_of(resource)
    kind, mechanisms = _service_type(spec), []
    node_ports = _node_ports(spec)
    allocate = value_or(spec, 'allocateLoadBalancerNodePorts', bool, True) if kind == 'LoadBalancer' else None
    if kind == 'LoadBalancer':
        mechanisms.append(kind)
    if kind == 'NodePort' or kind == 'LoadBalancer' and (allocate or node_ports):
        mechanisms.append('NodePort')
    if node_ports and kind not in ('NodePort', 'LoadBalancer'):
        return unknown('InconsistentNodePortDeclaration', serviceType=kind, nodePorts=node_ports)
    violations = tuple({'mechanism': item} for item in mechanisms if ExposureApproval(target, item) not in policy.exposure)
    return declaration(violations, serviceType=kind, nodePorts=node_ports,
                       exposureMechanisms=tuple(mechanisms), allocateLoadBalancerNodePorts=allocate)


def _address_violations(observed: tuple, target: NamespacedName,
                        approvals: frozenset[ExternalAddressApproval]) -> tuple[tuple[dict, ...], tuple[str, ...]]:
    violations, unresolved = [], []
    for raw in observed:
        try:
            address = ip_address(raw) if type(raw) is str and '%' not in raw else None
        except ValueError:
            address = None
        if address is None:
            unresolved.append('InvalidExternalIP')
        elif ExternalAddressApproval(target, address) not in approvals:
            violations.append({'address': raw})
    return tuple(violations), tuple(unresolved)


def external_addresses(resource: Resource, inventory: Inventory, policy: ServicePolicy) -> Decision:
    observed = entries(spec_of(resource), 'externalIPs')
    version = recorded_version(resource, inventory)
    served = policy.external_ips_served
    if served is None and minor_version(version) in SUPPORTED_MINORS:
        served = True
    evidence = {'apiVersion': resource.properties.get('apiVersion'), 'serverVersion': version, 'externalIPs': observed}
    if evidence['apiVersion'] != 'v1' or served is False and observed:
        return unknown('ExternalIPSemanticsUnavailable', **evidence)
    if served is False:
        return inapplicable('ExternalIPsOutsideServedAPI', **evidence)
    if policy.external_addresses is None:
        return unknown('ExternalIPAddressPolicyUnavailable', **evidence)
    violations, unresolved = _address_violations(observed, name_of(resource), policy.external_addresses)
    if served is None and not violations:
        return unknown('ExternalIPSemanticsUnavailable', **evidence)
    return declaration(violations, unresolved, **evidence)


def source_ranges(resource: Resource, policy: ServicePolicy) -> Decision:
    spec = spec_of(resource)
    kind = _service_type(spec)
    if kind != 'LoadBalancer':
        return inapplicable('NotLoadBalancer', serviceType=kind)
    controller = value_or(spec, 'loadBalancerClass', str, None)
    target = name_of(resource)
    declared = entries(spec, 'loadBalancerSourceRanges')
    source, ranges = _range_policy(target, controller, policy)
    evidence = {'serviceType': kind, 'controllerClass': controller, 'sourceRanges': declared, 'rangePolicy': source}
    if not declared and ranges is not None:
        return declaration(({'reason': 'MissingSourceRanges'},), **evidence)
    violations, unresolved = _range_violations(declared, ranges)
    if ranges is None and not violations:
        return unknown('LoadBalancerRangePolicyUnavailable', unresolved=unresolved, **evidence)
    return declaration(violations, unresolved, **evidence)


def _range_policy(target: NamespacedName, controller: str | None, policy: ServicePolicy) -> tuple[str, tuple | None]:
    for item in policy.load_balancer_ranges or ():
        if item.service == target and item.controller_class == controller:
            return 'service', item.ranges
    for item in policy.load_balancer_defaults:
        if item.controller_class == controller:
            return 'classDefault', item.ranges
    return 'none', None


def _range_violations(declared: tuple, ranges: tuple[IPNetwork, ...] | None) -> tuple[tuple[dict, ...], tuple[str, ...]]:
    violations, unresolved = [], []
    for raw in declared:
        try:
            network = cidr(raw)
            unapproved = network.prefixlen == 0 if ranges is None else not within_ranges(network, ranges)
            if unapproved:
                violations.append({'range': raw})
        except Unobserved as error:
            unresolved.append(str(error))
    return tuple(violations), tuple(unresolved)
