"""The display filter for instances with a public address behind a network ACL that lets everything in (X-82)."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts.ec2_api import in_vpc, instance, network_acl, subnet
from tests.contract.aws_account import ACCOUNT, SyntheticAccount


OPEN, CLOSED = ((100, 'allow'),), ((100, 'allow', 443),)
RULES = {'vpc-1': {'subnet-open': OPEN, 'subnet-closed': CLOSED}, 'vpc-2': {'subnet-other': CLOSED}}


def _instance(name, vpc, subnet_id, address=None):
    outside = {'Association': {'PublicIp': address, 'PublicDnsName': '', 'IpOwnerId': 'amazon'}} if address else {}
    return {**instance(name), 'VpcId': vpc, 'SubnetId': subnet_id, 'NetworkInterfaces': [{
        'NetworkInterfaceId': 'eni-' + name, 'VpcId': vpc, 'SubnetId': subnet_id, 'Groups': [], 'OwnerId': ACCOUNT,
        'PrivateIpAddress': '10.0.1.5', 'PrivateIpAddresses': [], 'Ipv6Addresses': [], **outside}]}


INSTANCES = [_instance('i-open', 'vpc-1', 'subnet-open', '203.0.113.1'), _instance('i-inside', 'vpc-1', 'subnet-open'),
             _instance('i-closed', 'vpc-1', 'subnet-closed', '203.0.113.2'),
             _instance('i-other', 'vpc-2', 'subnet-other', '203.0.113.3')]


def _instances(request):
    found = in_vpc('Instances', INSTANCES)(request)['Instances']
    return {'Reservations': [{'ReservationId': 'r-' + one['InstanceId'], 'OwnerId': ACCOUNT, 'Groups': [], 'Instances': [one]}
                             for one in found]}


def _account():
    places = [(vpc, name, rules) for vpc, subnets in RULES.items() for name, rules in subnets.items()]
    return {
        'ec2:DescribeVpcs': {'Vpcs': [{'VpcId': vpc, 'State': 'available', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False,
                                       'OwnerId': ACCOUNT} for vpc in RULES]},
        'ec2:DescribeNetworkAcls': in_vpc('NetworkAcls', [
            {**network_acl('acl-' + name, [name], *rules), 'VpcId': vpc} for vpc, name, rules in places]),
        'ec2:DescribeSubnets': in_vpc('Subnets', [{**subnet(name), 'VpcId': vpc} for vpc, name, _ in places]),
        'ec2:DescribeInstances': _instances}


@pytest.mark.parametrize('services, flagged', [
    pytest.param(['ec2', 'vpc'], 1, id='both services'),
    pytest.param(['ec2'], 0, id='network ACLs were not collected')])
def test_only_the_public_instance_behind_an_open_network_acl_is_listed(tmp_path, services, flagged):
    run = scanner.scan_aws(SyntheticAccount(_account()), services, tmp_path)
    ec2 = run.results()['services']['ec2']
    found = ec2['filters']['ec2-instance-with-open-nacls']
    regions = [name for name, region in ec2['regions'].items() if region['vpcs']]
    assert found['items'] == [f'ec2.regions.{region}.vpcs.vpc-1.instances.i-open.network_interfaces.eni-i-open'
                              for region in regions][:flagged]
    assert found['checked_items'] == len(INSTANCES) and len(regions) == 1
