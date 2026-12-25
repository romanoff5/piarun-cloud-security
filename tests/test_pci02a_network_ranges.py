"""PCI-02A: telling "not met" from "unknown" evaluates a condition twice, which must not double the work (D-16)."""
import netaddr
import pytest

from ScoutSuite.core.conditions import pass_condition
from ScoutSuite.core.undetermined import decide


RANGES = [f'10.{number}.0.0/16' for number in range(200)]


@pytest.mark.parametrize('network, ranges, inside', [
    ('10.7.1.0/24', RANGES, True), ('10.7.0.0/16', RANGES, True), ('10.0.0.0/8', RANGES, False), ('0.0.0.0/0', RANGES, False),
    ('192.0.2.1/32', '192.0.2.0/24', True), ('2001:db8::/64', ['2001:db8::/32'], True), ('2001:db8::/64', RANGES, False),
    ('10.7.1.0/24', [], False), ('10.7.1.0/24', [*RANGES, 'not a range'], True)])
def test_a_network_is_inside_a_range_or_not(network, ranges, inside):
    assert pass_condition(network, 'inSubnets', ranges) is inside
    assert pass_condition(network, 'notInSubnets', ranges) is not inside
    assert decide(network, 'inSubnets', ranges) is inside


@pytest.mark.parametrize('network, ranges', [('sg-1', RANGES), (None, RANGES), ('192.0.2.0/24', ['not a range'])])
def test_an_unusable_value_is_an_error_and_unknown(network, ranges):
    for _ in range(2):  # An error must not be remembered as an answer.
        with pytest.raises(Exception):
            pass_condition(network, 'inSubnets', ranges)
        assert decide(network, 'inSubnets', ranges) is None


def test_many_networks_read_each_range_once(monkeypatch):
    reads, read = [], netaddr.IPNetwork.__init__

    def counted(self, *args, **more):
        reads.append(args)
        read(self, *args, **more)

    monkeypatch.setattr(netaddr.IPNetwork, '__init__', counted)
    ranges = [f'172.16.{number}.0/24' for number in range(100)]
    for number in range(50):
        assert decide(f'198.51.100.{number}/32', 'inSubnets', ranges) is False
        assert pass_condition(f'198.51.100.{number}/32', 'inSubnets', ranges) is False
    assert len(reads) <= len(ranges) + 50
