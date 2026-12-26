"""PCI-02A: whether a network is inside of a range, and that many networks do not read the ranges again (D-16)."""
import ipaddress

import pytest

from tests.rule_runs import decide


RANGES = [f'10.{number}.0.0/16' for number in range(200)]


@pytest.mark.parametrize('network, ranges, inside', [
    ('10.7.1.0/24', RANGES, True), ('10.7.0.0/16', RANGES, True), ('10.0.0.0/8', RANGES, False), ('0.0.0.0/0', RANGES, False),
    ('192.0.2.1/32', '192.0.2.0/24', True), ('2001:db8::/64', ['2001:db8::/32'], True), ('2001:db8::/64', RANGES, False),
    ('10.7.1.0/24', [], False)])
def test_a_network_is_inside_a_range_or_not(network, ranges, inside):
    assert decide(network, 'inSubnets', ranges) is inside
    assert decide(network, 'notInSubnets', ranges) is not inside


@pytest.mark.parametrize('network, ranges', [('sg-1', RANGES), (None, RANGES), ('192.0.2.0/24', ['not a range']),
                                             ('10.7.1.0/24', [*RANGES, 'not a range'])])
def test_an_unusable_value_is_unknown(network, ranges):
    for _ in range(2):  # An error must not be remembered as an answer.
        assert decide(network, 'inSubnets', ranges) is None


def test_many_networks_read_each_range_once(monkeypatch):
    reads, read = [], ipaddress.ip_network

    def counted(*args, **more):
        reads.append(args)
        return read(*args, **more)

    monkeypatch.setattr(ipaddress, 'ip_network', counted)
    ranges = [f'172.16.{number}.0/24' for number in range(100)]
    for number in range(50):
        assert decide(f'198.51.100.{number}/32', 'inSubnets', ranges) is False
    assert 0 < len(reads) <= len(ranges) + 50
