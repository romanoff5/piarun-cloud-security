"""Names of networks from a list of address ranges, such as the one that AWS publishes."""
import ipaddress


class CidrNames:
    """ranges: entries with `ip_prefix`, and with their name under `key`."""

    def __init__(self, ranges: list, key: str):
        self._ranges = [(ipaddress.ip_network(entry['ip_prefix'], strict=False), entry) for entry in ranges]
        self._key = key
        self._known = {'0.0.0.0/0': 'All'}  # Accounts repeat the same networks, and the list has thousands of ranges.

    def of(self, cidr: str) -> str:
        """The name of the first range that contains the network."""
        if cidr not in self._known:
            self._known[cidr] = self._search(ipaddress.ip_network(cidr, strict=False))
        return self._known[cidr]

    def _search(self, network):
        for known, entry in self._ranges:
            if known.version == network.version and network.subnet_of(known):
                return entry[self._key].strip()  # Lists of users can have ranges without a name.
        return 'Unknown CIDR'

    def add_to(self, port: dict) -> None:
        """Name every network in the grants of a port."""
        if 'cidrs' in port:
            networks = [grant['CIDR'] if isinstance(grant, dict) else grant for grant in port['cidrs']]
            port['cidrs'] = [{'CIDR': network, 'CIDRName': self.of(network)} for network in networks]
