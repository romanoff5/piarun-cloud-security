"""Compare networks with long lists of known ranges, such as the published ranges of the AWS services."""
import functools

import netaddr


# A report compares thousands of grants with the same thousands of ranges, and reading a range is the slow part.
_network = functools.lru_cache(maxsize=65536)(netaddr.IPNetwork)


@functools.lru_cache(maxsize=4096)
def _is_inside(network, ranges):
    grant = _network(network)
    return any(grant in _network(known) for known in ranges)


def is_inside(network, ranges):
    """Whether one of the ranges (a list or a single one) contains the network. Unusable values raise an error."""
    return _is_inside(network, tuple(ranges) if type(ranges) is list else (ranges,))
