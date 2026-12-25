"""Decide whether address ranges together are the whole internet, such as 0.0.0.0/1 and 128.0.0.0/1."""
import functools
import ipaddress

ANYWHERE = {4: '0.0.0.0/0', 6: '::/0'}
# Names that AWS gives the range in security groups of EC2, and of RDS and Redshift.
RANGE_FIELDS = ('CIDR', 'CIDRIP')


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


# A rule asks about each range of a list, and many rules ask about the same list.
@functools.lru_cache(maxsize=4096)
def _whole_internet(cidrs):
    return whole_internet(cidrs)


def is_part_of_everyone(ranges, cidr):
    """Whether this range is needed for the ranges, such as [{'CIDR': '0.0.0.0/1'}], to let every address in."""
    return cidr in _whole_internet(tuple(entry[field] for entry in ranges for field in RANGE_FIELDS if field in entry))


def sources_of_everyone(ranges, versions):
    """Names from {name: CIDRs}: the first one that lets every address in, or else all that do so together."""
    for name, cidrs in ranges.items():
        if whole_internet(cidrs, versions):
            return [name]
    together = whole_internet([cidr for cidrs in ranges.values() for cidr in cidrs], versions)
    return [name for name, cidrs in ranges.items() if together.intersection(cidrs)]
