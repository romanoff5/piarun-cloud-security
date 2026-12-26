"""Network ACLs as the collector delivers them, and the names of protocols and ICMP types that reports use."""
import hashlib
from importlib import import_module

import pytest

from tests.contract.accounts.ec2_api import ANYWHERE, ANYWHERE_V6, acl_entry, in_vpc, network_acl
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.network_collection import collect, vpc


def acls_of(*acls):
    """(ACLs of the VPC, gaps)"""
    service, gaps, _ = collect('vpc', {'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1')]},
                                       'ec2:DescribeNetworkAcls': in_vpc('NetworkAcls', acls)})
    return service['regions'][REGION]['vpcs']['vpc-1']['network_acls'], gaps


def rule_of(**change):
    """The rule of the report for an entry of AWS that differs from "allow all" in these fields."""
    acl = {**network_acl('acl-1', []), 'Entries': [{**acl_entry(False, 100, 'allow'), **change}]}
    found, gaps = acls_of(acl)
    assert gaps == [] and found['acl-1']['rules']['egress'] == {}
    return found['acl-1']['rules']['ingress'][100]


def test_an_acl():
    raw = {**network_acl('acl-1', ['subnet-1'], (100, 'allow', 443), default=True),
           'Tags': [{'Key': 'Name', 'Value': 'front'}]}
    found, gaps = acls_of(raw, network_acl('acl-2', []))
    rest = {'RuleAction': 'deny', 'CidrBlock': ANYWHERE, 'protocol': 'ALL', 'port_range': '1-65535'}
    rules = {100: {'RuleAction': 'allow', 'CidrBlock': ANYWHERE, 'protocol': 'TCP', 'port_range': 443}, 32767: rest}
    expected = {**raw, 'id': 'acl-1', 'name': 'front', 'arn': f'arn:aws:vpc:{REGION}:{ACCOUNT}:network-acl/acl-1',
                'rules': {'ingress': rules, 'egress': rules}}
    del expected['NetworkAclId'], expected['Entries']
    assert gaps == [] and found['acl-1'] == expected and list(found) == ['acl-1', 'acl-2']
    assert found['acl-2']['name'] == 'acl-2'


@pytest.mark.parametrize('ports, text', [
    ((22, 22), 22), ((1000, 2000), '1000-2000'), ((0, 65535), '1-65535'), ((0, 0), '1-65535'), ((80, 0), '80-65535')])
def test_ports(ports, text):
    """One port stays a number. Zero is not a port, so it means the end of the range."""
    assert rule_of(Protocol='6', PortRange={'From': ports[0], 'To': ports[1]})['port_range'] == text


def test_a_rule_for_ipv6():
    entry = {**acl_entry(False, 101, 'allow'), 'Ipv6CidrBlock': ANYWHERE_V6}
    del entry['CidrBlock']
    found, _ = acls_of({**network_acl('acl-1', []), 'Entries': [entry]})
    assert found['acl-1']['rules']['ingress'][101] == {
        'RuleAction': 'allow', 'CidrBlock': ANYWHERE_V6, 'protocol': 'ALL', 'port_range': '1-65535'}


@pytest.mark.parametrize('number, name', [('-1', 'ALL'), ('1', 'ICMP'), ('17', 'UDP'), ('58', 'IPv6-ICMP'), ('50', 'ESP')])
def test_protocols(number, name):
    assert rule_of(Protocol=number)['protocol'] == name


def test_a_protocol_without_a_name():
    """The report has its number (X-50)."""
    odd = {**network_acl('acl-2', []), 'Entries': [{**acl_entry(False, 100, 'allow'), 'Protocol': '253'}]}
    found, gaps = acls_of(network_acl('acl-1', []), odd, network_acl('acl-3', []))
    assert gaps == [] and list(found) == ['acl-1', 'acl-2', 'acl-3']
    assert found['acl-2']['rules']['ingress'][100]['protocol'] == '253'


@pytest.mark.parametrize('module, name, number, digest', [
    ('vpc.protocols', 'PROTOCOLS', 139, 'a7648b0199d99d83939aba488f087e3e25e0fab144a97d7450aa562a1bbb2ab5'),
    ('ec2.icmp_types', 'ICMP_TYPES', 256, 'e0ba7ab7c3e29698f406d23d40a4d18e40c9fb75d69c10a5b37c7eff5c98d530')])
def test_every_name_is_the_one_that_reports_have_had(module, name, number, digest):
    """Names are part of the report, and rules compare with them. The digest is that of the lists until 2026-12-26."""
    found = getattr(import_module(f'piarun.providers.aws.resources.{module}'), name)
    text = '\n'.join(f'{key} {found[key]}' for key in sorted(found, key=int))
    assert len(found) == number and hashlib.sha256(text.encode()).hexdigest() == digest
