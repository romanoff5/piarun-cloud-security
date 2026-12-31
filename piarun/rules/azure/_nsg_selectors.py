"""Conservative selector comparisons for configured NSG priority."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from ipaddress import IPv4Network, IPv6Network, ip_network
from typing import TypeAlias, TypeVar

from piarun.rules.azure._rule import enum, sequence


_T = TypeVar('_T')
_Port: TypeAlias = tuple[int, int]
_Address: TypeAlias = IPv4Network | IPv6Network | str


class Coverage(Enum):
    DISJOINT = 'disjoint'
    COVERS = 'covers'
    UNRESOLVED = 'unresolved'


def _match(values: Mapping, name: str, parse: Callable[[object], _T | None]) -> tuple[_T, ...] | None:
    singular = values.get(name)
    plural = values.get(f'{name}s' if not name.endswith('Prefix') else f'{name}es')
    if singular not in (None, ''):
        value = parse(singular)
        return (value,) if value is not None and plural in (None, ()) else None
    return sequence(plural, parse) or None


def _address(value: object) -> _Address | None:
    if not isinstance(value, str) or '%' in value:
        return None
    if value in {'*', 'Internet'}:
        return value
    try:
        return ip_network(value)
    except ValueError:
        return None


def _port(value: object) -> _Port | None:
    if value == '*':
        return 0, 65535
    if not isinstance(value, str):
        return None
    start, _, stop = value.partition('-')
    stop = stop or start
    if not all(token.isascii() and token.isdecimal() and len(token) <= 5 for token in (start, stop)):
        return None
    bounds = int(start), int(stop)
    return bounds if 0 <= bounds[0] <= bounds[1] <= 65535 else None


def _addresses(values: Mapping, side: str) -> tuple[_Address, ...] | None:
    if values.get(f'{side}ApplicationSecurityGroups') not in (None, ()):
        return None
    return _match(values, f'{side}AddressPrefix', _address)


def _public(value: _Address) -> bool:
    if isinstance(value, str):
        return value in {'*', 'Internet'}
    return value.prefixlen == 0 or value.is_global and not value.is_multicast


def _address_relation(earlier: _Address, candidate: _Address) -> Coverage:
    if earlier == '*' or earlier == candidate:
        return Coverage.COVERS
    if isinstance(earlier, str) or isinstance(candidate, str):
        return Coverage.UNRESOLVED
    if earlier.version != candidate.version or not earlier.overlaps(candidate):
        return Coverage.DISJOINT
    return Coverage.COVERS if candidate.subnet_of(earlier) else Coverage.UNRESOLVED


def _port_relation(earlier: _Port, candidate: _Port) -> Coverage:
    if earlier[1] < candidate[0] or candidate[1] < earlier[0]:
        return Coverage.DISJOINT
    return Coverage.COVERS if earlier[0] <= candidate[0] <= candidate[1] <= earlier[1] else Coverage.UNRESOLVED


def _relation(earlier: tuple | None, candidate: tuple | None, compare: Callable) -> Coverage:
    if not earlier or not candidate:
        return Coverage.UNRESOLVED
    comparisons = tuple(tuple(compare(left, right) for left in earlier) for right in candidate)
    if all(Coverage.COVERS in results for results in comparisons):
        return Coverage.COVERS
    if all(all(result is Coverage.DISJOINT for result in results) for results in comparisons):
        return Coverage.DISJOINT
    return Coverage.UNRESOLVED


def _compatible_families(source: _Address, dest: _Address) -> bool:
    return isinstance(source, str) or isinstance(dest, str) or source.version == dest.version


@dataclass(frozen=True, slots=True)
class PacketScope:
    protocol: str | None
    sources: tuple[_Address, ...] | None
    destinations: tuple[_Address, ...] | None
    source_ports: tuple[_Port, ...] | None
    destination_ports: tuple[_Port, ...] | None

    @classmethod
    def from_rule(cls, values: Mapping) -> 'PacketScope':
        protocol = enum(values.get('protocol'), 'Tcp', 'Udp', '*', 'Icmp', 'Esp', 'Ah')
        return cls(protocol, _addresses(values, 'source'), _addresses(values, 'destination'),
                   _match(values, 'sourcePortRange', _port), _match(values, 'destinationPortRange', _port))

    def public_only(self) -> tuple[_Address, ...] | None:
        return None if self.sources is None else tuple(source for source in self.sources if _public(source))

    def address_families_overlap(self) -> bool:
        return any(_compatible_families(source, destination) for source in self.public_only() or ()
                   for destination in self.destinations or ())

    def ready(self) -> bool:
        return all((self.protocol, self.sources, self.destinations, self.source_ports, self.destination_ports))

    def against(self, candidate: 'PacketScope') -> Coverage:
        protocol = _relation((self.protocol,) if self.protocol else None,
                             (candidate.protocol,) if candidate.protocol else None, _protocol_relation)
        coverage = (
            protocol,
            _relation(self.sources, candidate.sources, _address_relation),
            _relation(self.destinations, candidate.destinations, _address_relation),
            _relation(self.source_ports, candidate.source_ports, _port_relation),
            _relation(self.destination_ports, candidate.destination_ports, _port_relation),
        )
        if Coverage.DISJOINT in coverage:
            return Coverage.DISJOINT
        return Coverage.COVERS if all(part is Coverage.COVERS for part in coverage) else Coverage.UNRESOLVED

    def evidence(self) -> dict:
        return {
            'protocol': self.protocol,
            'sourcePrefixes': None if self.sources is None else tuple(str(value) for value in self.sources),
            'destinationPrefixes': None if self.destinations is None else tuple(str(value) for value in self.destinations),
            'sourcePorts': self.source_ports,
            'destinationPorts': self.destination_ports,
        }


def _protocol_relation(earlier: str, candidate: str) -> Coverage:
    if earlier in (candidate, '*'):
        return Coverage.COVERS
    return Coverage.UNRESOLVED if candidate == '*' else Coverage.DISJOINT


def requested_ports(scope: PacketScope, ports: frozenset[int]) -> tuple[_Port, ...] | None:
    if scope.destination_ports is None:
        return None
    return tuple((port, port) for port in sorted(ports)
                 if any(start <= port <= end for start, end in scope.destination_ports))
