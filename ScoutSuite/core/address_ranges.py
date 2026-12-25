"""Decide whether address ranges together are the whole internet, such as 0.0.0.0/1 and 128.0.0.0/1."""
import ipaddress

ANYWHERE = {4: '0.0.0.0/0', 6: '::/0'}


def covers_everything(networks, version):
    """True if the networks together are the whole address space, such as two /1 halves."""
    return list(ipaddress.collapse_addresses(networks)) == [ipaddress.ip_network(ANYWHERE[version])]


def _network(cidr):
    try:
        return ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return None


def whole_internet(cidrs, versions=(4, 6)):
    """The ranges that together are every IPv4 or every IPv6 address, or an empty set.

    Ranges inside of another one are left out, because they open nothing more. Text that is no range is ignored.
    """
    found = set()
    for version in versions:
        if ANYWHERE[version] in cidrs:
            found.add(ANYWHERE[version])
            continue
        networks = {cidr: network for cidr in cidrs if (network := _network(cidr)) and network.version == version}
        if covers_everything(networks.values(), version):
            found.update(cidr for cidr, network in networks.items()
                         if not any(network != other and network.subnet_of(other) for other in networks.values()))
    return found


def sources_of_everyone(ranges, versions):
    """Names from {name: CIDRs}: the first one that lets every address in, or else all that do so together."""
    for name, cidrs in ranges.items():
        if whole_internet(cidrs, versions):
            return [name]
    together = whole_internet([cidr for cidrs in ranges.values() for cidr in cidrs], versions)
    return [name for name, cidrs in ranges.items() if together.intersection(cidrs)]
