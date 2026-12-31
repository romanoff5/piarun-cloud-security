"""IPv4 firewall observations with an explicit Azure-services sentinel."""

from enum import Enum
from ipaddress import IPv4Address

from piarun.model import Resource
from piarun.rules.azure._rule import field


class FirewallMode(Enum):
    WIDE = 'wide'
    AZURE_SERVICES = 'azure_services'


def ipv4_range(resource: Resource) -> tuple[IPv4Address, IPv4Address] | None:
    start = _ipv4(field(resource, 'properties.startIpAddress'))
    end = _ipv4(field(resource, 'properties.endIpAddress'))
    return (start, end) if start is not None and end is not None and start <= end else None


def _ipv4(value: object) -> IPv4Address | None:
    if not isinstance(value, str):
        return None
    try:
        return IPv4Address(value)
    except ValueError:
        return None


def matches(bounds: tuple[IPv4Address, IPv4Address], mode: FirewallMode, minimum: int) -> bool:
    start, end = map(int, bounds)
    azure_services = start == end == 0
    if mode is FirewallMode.AZURE_SERVICES:
        return azure_services
    return not azure_services and end - start + 1 >= minimum
