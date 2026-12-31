"""The list of address ranges that AWS publishes, https://docs.aws.amazon.com/vpc/latest/userguide/aws-ip-ranges.html"""
from datetime import datetime, timezone
import ipaddress
import json
from types import SimpleNamespace

import pytest

from tests.fixtures import ROOT
from tests.rule_runs import flagged


SNAPSHOT = ROOT / 'data/aws/ip-ranges.json'  # As AWS published it.
PRODUCT_LIST = ROOT / 'ScoutSuite/data/aws/ip-ranges/aws.json'  # What the rules read, and what is installed.
PUBLISHED = json.loads(PRODUCT_LIST.read_text(encoding='utf-8'))
FAMILIES = [('prefixes', 'ip_prefix', 4), ('ipv6_prefixes', 'ipv6_prefix', 6)]
RULE = SimpleNamespace(filename='ec2-security-group-whitelists-aws.json')


def test_the_product_has_the_snapshot_unchanged():
    """Whoever replaces the snapshot copies it to the product, too."""
    assert PRODUCT_LIST.read_text(encoding='utf-8') == SNAPSHOT.read_text(encoding='utf-8')


def test_the_list_is_not_older_than_the_one_for_x_108():
    published = datetime.strptime(PUBLISHED['createDate'], '%Y-%m-%d-%H-%M-%S').replace(tzinfo=timezone.utc)
    assert published == datetime.fromtimestamp(int(PUBLISHED['syncToken']), timezone.utc)
    assert published >= datetime(2026, 12, 31, tzinfo=timezone.utc)


@pytest.mark.parametrize('family, field, version', FAMILIES)
def test_every_entry_is_a_public_network_with_a_region_and_a_service(family, field, version):
    entries = PUBLISHED[family]
    networks = [ipaddress.ip_network(entry[field]) for entry in entries]
    assert len(entries) > 1000
    assert {network.version for network in networks} == {version}
    assert all(network.is_global for network in networks)
    assert all(entry.keys() == {field, 'region', 'service', 'network_border_group'} for entry in entries)
    assert all(all(entry.values()) for entry in entries)


@pytest.mark.parametrize('family, field, version', FAMILIES)
def test_no_entry_covers_a_large_part_of_the_internet(family, field, version):
    """One wrong entry such as 0.0.0.0/0 would turn every address into one of AWS."""
    assert min(ipaddress.ip_network(entry[field]).prefixlen for entry in PUBLISHED[family]) >= {4: 9, 6: 20}[version]


@pytest.mark.parametrize('network, of_aws', [
    ('23.20.0.0/14', True),  # Since 2022 or before.
    ('35.60.0.0/15', True), ('191.166.0.0/16', True), ('51.151.0.0/18', True),  # Mexico, Europe.
    ('203.0.113.0/24', False), ('10.0.0.0/8', False), ('0.0.0.0/0', False)])
def test_a_security_group_that_admits_a_network_of_aws(network, of_aws):
    group = {'rules': {'ingress': {'protocols': {'TCP': {'ports': {'443': {'cidrs': [{'CIDR': network}]}}}}}}}
    services = {'ec2': {'regions': {'us-east-1': {'vpcs': {'vpc-1': {'security_groups': {'sg-1': group}}}}}}}
    assert bool(flagged(RULE, services)) is of_aws
