"""Read-only EC2 direct HTTPS exposure candidate from public ENIs and linked SGs.

The rule does not assert full Internet reachability: routes, NACLs, host firewalls,
listener state and application behavior are outside this inventory-based signal.
"""
from ipaddress import IPv6Address, AddressValueError

from piarun.providers.aws.address_ranges import whole_internet


def _port_covers_443(key):
    if key in ('443', '1-65535', '0-65535'):
        return True
    try:
        lo, hi = (int(part) for part in str(key).split('-', 1))
        return lo <= 443 <= hi
    except (TypeError, ValueError):
        return False


def _public_ipv6(eni):
    addresses = eni.get('Ipv6Addresses', [])
    if not isinstance(addresses, list):
        return None
    for item in addresses:
        if not isinstance(item, dict):
            return None
        value = item.get('Ipv6Address')
        if not value:
            continue
        try:
            if IPv6Address(value).is_global:
                return True
        except (AddressValueError, TypeError):
            return None
    return False


def https_sources(group):
    """([(protocol, port, CIDR)] of the ingress rules for TCP/443, whether all of them could be read)."""
    try:
        protocols = group['rules']['ingress']['protocols']
        ports = [(name, key, port) for name in ('TCP', 'ALL') if name in protocols
                 for key, port in protocols[name]['ports'].items() if _port_covers_443(key)]
    except (AttributeError, KeyError, TypeError):
        return [], False
    rows, complete = [], True
    for name, key, port in ports:
        cidrs = port.get('cidrs', []) if isinstance(port, dict) else None
        if not isinstance(cidrs, list) or not all(isinstance(entry, dict) for entry in cidrs):
            complete = False
            continue
        rows += [(name, key, entry.get('CIDR')) for entry in cidrs]
    return rows, complete


def world_ranges(rows, ipv4, ipv6):
    """The CIDRs of the rows that together open the port to every address of a family that the interface has."""
    versions = [version for version, public in ((4, ipv4), (6, ipv6)) if public]
    return whole_internet([cidr for *_, cidr in rows], versions)


def _ingress_world_https(group, ipv4, ipv6):
    rows, complete = https_sources(group)
    return True if world_ranges(rows, ipv4, ipv6) else False if complete else None


def classify_direct_public_https(instance, security_groups):
    """Return exposed / not_exposed / unknown; do not infer PASS on missing SG data."""
    if not isinstance(instance, dict) or not isinstance(security_groups, dict):
        return 'unknown'
    # Stopped/terminated instances cannot currently serve traffic. Retain
    # UNKNOWN for pending/transitional states rather than asserting exposure.
    state = instance.get('State')
    if not isinstance(state, dict) or not isinstance(state.get('Name'), str):
        return 'unknown'
    lifecycle = state['Name'].lower()
    if lifecycle in ('stopped', 'stopping', 'shutting-down', 'terminated'):
        return 'not_applicable'
    if lifecycle != 'running':
        return 'unknown'
    interfaces = instance.get('network_interfaces')
    if not isinstance(interfaces, dict) or not interfaces:
        return 'unknown'
    unknown = False
    for eni in interfaces.values():
        if not isinstance(eni, dict):
            unknown = True
            continue
        association = eni.get('Association')
        ipv4 = isinstance(association, dict) and bool(association.get('PublicIp'))
        ipv6 = _public_ipv6(eni)
        if ipv6 is None:
            unknown = True
        if not ipv4 and not ipv6:
            continue
        groups = eni.get('Groups')
        if not isinstance(groups, list) or not groups:
            unknown = True
            continue
        rows = []  # The groups of an interface add up.
        for ref in groups:
            group_id = ref.get('GroupId') if isinstance(ref, dict) else None
            if not group_id or group_id not in security_groups:
                unknown = True
                continue
            found, complete = https_sources(security_groups[group_id])
            rows += found
            unknown = unknown or not complete
        if world_ranges(rows, ipv4, ipv6 is True):
            return 'exposed'
    return 'unknown' if unknown else 'not_exposed'
