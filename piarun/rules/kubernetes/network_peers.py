"""Interpret the address, peer and port breadth of one NetworkPolicy rule."""

from __future__ import annotations

from collections.abc import Mapping
import re

from piarun.rules.kubernetes.network_evidence import cidr, value_or, within_ranges
from piarun.rules.kubernetes.network_profile import IPNetwork
from piarun.rules.kubernetes.network_selectors import selector
from piarun.rules.kubernetes.workload_evidence import ABSENT, Unobserved, document, entries, field


_PORT_NAME = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,13}[a-z0-9])?')


def _address_block(block: object, permitted: tuple[IPNetwork, ...]) -> tuple[bool, str]:
    block = document(block, optional=False)
    network = cidr(block.get('cidr', ABSENT))
    exclusions = tuple(cidr(item) for item in entries(block, 'except'))
    if any(item.version != network.version or item == network or not item.subnet_of(network) for item in exclusions):
        raise Unobserved('InvalidIPBlockExclusion')
    if within_ranges(network, (), exclusions):
        return False, ''
    return True, '' if within_ranges(network, permitted, exclusions) else 'UnapprovedCIDR'


def _peer(peer: Mapping, permitted: tuple[IPNetwork, ...]) -> tuple[bool, str]:
    namespace, pod = peer.get('namespaceSelector', ABSENT), peer.get('podSelector', ABSENT)
    if 'ipBlock' in peer:
        if namespace is not ABSENT or pod is not ABSENT:
            raise Unobserved('ConflictingNetworkPolicyPeer')
        return _address_block(peer['ipBlock'], permitted)
    if namespace is ABSENT and pod is ABSENT:
        raise Unobserved('EmptyNetworkPolicyPeer')
    namespace_terms, pod_terms = selector(namespace), selector(pod)
    if namespace_terms or pod_terms:
        return True, ''
    return True, 'AllPodNamespaces' if namespace is not ABSENT else 'AllNamespacePods'


def _port(port: Mapping) -> bool:
    protocol = value_or(port, 'protocol', str, 'TCP')
    number, end = field(port, 'port', str, int), field(port, 'endPort', int)
    if protocol not in ('TCP', 'UDP', 'SCTP'):
        raise Unobserved('InvalidNetworkPolicyProtocol')
    if number is ABSENT and end is ABSENT:
        return True
    if type(number) is str and end is ABSENT and _PORT_NAME.fullmatch(number) and any(c.isalpha() for c in number):
        return False
    if type(number) is not int or not 1 <= number <= 65535 or end is not ABSENT and not number <= end <= 65535:
        raise Unobserved('InvalidNetworkPolicyPort')
    return number == 1 and end == 65535


def breadth(rule: Mapping, peers_field: str, permitted: tuple[IPNetwork, ...]) -> tuple[str, ...]:
    peers, ports = entries(rule, peers_field), entries(rule, 'ports')
    observations = tuple(_peer(document(peer, optional=False), permitted) for peer in peers)
    unrestricted_ports = tuple(_port(document(port, optional=False)) for port in ports)
    if peers and not any(active for active, _ in observations):
        return ()
    reasons = {reason for _, reason in observations if reason}
    if not peers:
        reasons.add('AllPeers')
    if not ports or any(unrestricted_ports):
        reasons.add('UnrestrictedPorts')
    return tuple(sorted(reasons))
