"""Operators for address ranges (RFC 4632, RFC 4291) and ports."""
from __future__ import annotations

import bisect
from collections.abc import Iterable, Mapping
import functools
import ipaddress
import re
from typing import Any

from piarun.rules.answers import Undecided, any_element
from piarun.rules.reading import is_missing, plain_text, text_of, texts_of


Network = ipaddress.IPv4Network | ipaddress.IPv6Network
RANGE_FIELDS = ('CIDR', 'CIDRIP')
PORTS = re.compile(r'([0-9]{1,5})(?:-([0-9]{1,5}))?')
REMEMBERED = 65_536  # Texts of ranges. The same ones come back for each rule and each entry of a security group.


@functools.lru_cache(maxsize=REMEMBERED)
def _parsed(text: str) -> Network | None:
    try:
        return ipaddress.ip_network(text, strict=False)
    except ValueError:
        return None


def network_of(value: Any) -> Network:
    """A range. A single address is a range of one."""
    found = _parsed(plain_text(value, 'not an address range'))
    if found is None:
        raise Undecided('not an address range')
    return found


class Ranges:
    """Many known ranges, in which one is found without comparing it with each of them."""

    def __init__(self, texts: Iterable[str]) -> None:
        self._starts: dict[int, list[int]] = {4: [], 6: []}
        self._ends: dict[int, list[int]] = {4: [], 6: []}
        for network in sorted(map(network_of, texts), key=lambda one: (one.version, int(one[0]), -one.num_addresses)):
            starts, ends = self._starts[network.version], self._ends[network.version]
            if not ends or int(network[-1]) > ends[-1]:  # Two ranges are apart, or one is inside of the other.
                starts.append(int(network[0]))
                ends.append(int(network[-1]))

    def hold(self, network: Network) -> bool:
        """Whether one of the ranges has the whole network."""
        starts, ends = self._starts[network.version], self._ends[network.version]
        place = bisect.bisect_right(starts, int(network[0])) - 1
        return place >= 0 and int(network[-1]) <= ends[place]

    def size(self, version: int) -> int:
        """Number of addresses in all ranges together."""
        return sum(end - start + 1 for start, end in zip(self._starts[version], self._ends[version]))


def in_subnets(value: Any, expected: Any) -> bool:
    known = expected if isinstance(expected, Ranges) else Ranges(texts_of(expected))
    return known.hold(network_of(value))


def not_in_subnets(value: Any, expected: Any) -> bool:
    return not in_subnets(value, expected)


def is_subnet_range(value: Any, _: Any) -> bool:
    return network_of(value).num_addresses > 1


def is_private_subnet(value: Any, _: Any) -> bool:
    """Private as in the special-purpose registry of IANA, which the standard library follows."""
    return network_of(value).is_private


def is_public_subnet(value: Any, _: Any) -> bool:
    return not is_private_subnet(value, None)


def _listed(entry: Any) -> Network:
    if not isinstance(entry, Mapping):
        raise Undecided('an entry without an address range')
    field = next((name for name in RANGE_FIELDS if not is_missing(entry.get(name))), None)
    return network_of(entry.get(field or ''))


def _is_needed(wanted: Network, listed: list[Network]) -> bool:
    """Whether everyone gets in with the listed ranges and not without this one. Inside of a larger one it opens nothing more."""
    others = [other for other in listed if other.version == wanted.version and other != wanted]
    return not any(wanted.subnet_of(other) for other in others) and _closes_the_rest(wanted, others)  # type: ignore[arg-type]


def _closes_the_rest(wanted: Network, others: Iterable[Network]) -> bool:
    """Whether ranges beside the wanted one are everything else."""
    beside = Ranges(str(other) for other in others if not other.overlaps(wanted))
    return beside.size(wanted.version) + wanted.num_addresses == 2 ** wanted.max_prefixlen


def open_to_everyone_with(value: Any, expected: Any) -> bool:
    if not isinstance(value, (tuple, list)):
        raise Undecided('not a list of ranges')
    wanted, listed, unread = network_of(text_of(expected)), [], []
    for entry in value:
        try:
            listed.append(_listed(entry))
        except Undecided as reason:
            unread.append(str(reason))
    if wanted in listed and _is_needed(wanted, listed):
        return True
    if unread:
        raise Undecided(unread[0])
    return False


def _ports(value: Any) -> tuple[int, int]:
    found = PORTS.fullmatch(text_of(value).strip())
    if not found:
        raise Undecided('not a port')
    first = int(found[1])
    return first, int(found[2] or first)


def ports_in_port_list(value: Any, expected: Any) -> bool:
    wanted = [_ports(port) for port in (expected if isinstance(expected, (tuple, list)) else [expected])]

    def has_one(entry: Any) -> bool:
        first, last = _ports(entry)
        return any(first <= end and start <= last for start, end in wanted)

    return any_element(value if isinstance(value, (tuple, list)) else [value], has_one)
