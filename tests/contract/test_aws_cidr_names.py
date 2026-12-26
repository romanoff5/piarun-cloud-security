"""Names of networks in security groups, from lists of address ranges such as the one that AWS publishes."""
import pytest

from piarun.providers.aws.resources.ec2.cidr_names import CidrNames

RANGES = [{'ip_prefix': '192.0.2.0/24', 'site': ' office '}, {'ip_prefix': '192.0.0.0/16', 'site': 'all sites'}]


@pytest.mark.parametrize('cidr, name', [
    ('0.0.0.0/0', 'All'), ('192.0.2.0/24', 'office'), ('192.0.2.17/32', 'office'), ('192.0.2.17/25', 'office'),
    ('192.0.3.0/24', 'all sites'), ('192.0.0.0/8', 'Unknown CIDR'), ('198.51.100.0/24', 'Unknown CIDR'),
    ('::/0', 'Unknown CIDR'), ('2001:db8::/64', 'Unknown CIDR')])
def test_the_first_range_that_contains_a_network_names_it(cidr, name):
    assert CidrNames(RANGES, 'site').of(cidr) == name


def test_names_are_added_to_the_grants_of_a_port():
    port = {'cidrs': [{'CIDR': '192.0.2.0/24'}, '0.0.0.0/0'], 'security_groups': []}
    CidrNames(RANGES, 'site').add_to(port)
    assert port == {'security_groups': [], 'cidrs': [
        {'CIDR': '192.0.2.0/24', 'CIDRName': 'office'}, {'CIDR': '0.0.0.0/0', 'CIDRName': 'All'}]}
    port = {'security_groups': []}
    CidrNames(RANGES, 'site').add_to(port)
    assert port == {'security_groups': []}


def test_a_network_without_a_range_keeps_no_name_from_another_list():
    """Two scans of one process can use different lists."""
    assert CidrNames(RANGES, 'site').of('192.0.2.0/24') == 'office'
    assert CidrNames([], 'site').of('192.0.2.0/24') == 'Unknown CIDR'


def test_a_range_without_a_name_matters_only_if_it_is_needed():
    names = CidrNames([{'ip_prefix': '198.51.100.0/24'}, *RANGES], 'site')
    assert names.of('192.0.2.0/24') == 'office'
    with pytest.raises(KeyError):
        names.of('198.51.100.7/32')
