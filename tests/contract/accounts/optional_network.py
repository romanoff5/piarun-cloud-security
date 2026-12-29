"""EC2 and VPC for rules that the default ruleset does not enable. The user names the networks that are known."""
from tests.contract.accounts.ec2_api import in_vpc, instance, network_acl, permission, security_group, subnet
from tests.contract.aws_account import ACCOUNT


SERVICES = ('ec2', 'vpc')
# https://ip-ranges.amazonaws.com/ip-ranges.json has the first one. The others are reserved for documentation, RFC 5737.
OF_AWS, OF_A_STRANGER = '3.5.140.0/22', '198.51.100.0/24'
ELASTIC, OFFICE = '203.0.113.10/32', '192.0.2.0/24'
# The file of the option --ip-ranges.
KNOWN = {'prefixes': [{'ip_prefix': ELASTIC, 'is_elastic': True, 'name': 'own'},
                      {'ip_prefix': OFFICE, 'is_elastic': False, 'name': 'office'}]}
CLOSED, OPEN = ((100, 'allow', 443),), ((100, 'allow'),)

GOOD_GROUPS = [security_group('sg-inside', [permission('tcp', 443)]),
               security_group('sg-elastic', [permission('tcp', 443, source=ELASTIC)])]
BAD_GROUPS = [security_group('sg-aws', [permission('tcp', 443, source=OF_AWS)]),
              security_group('sg-stranger', [permission('tcp', 443, source=OF_A_STRANGER)]),
              security_group('sg-office', [permission('tcp', 443, source=OFFICE)])]
GOOD_ACLS = [network_acl('acl-closed', ['subnet-closed'], *CLOSED)]
BAD_ACLS = [network_acl('acl-default', ['subnet-default'], *OPEN, default=True)]


def _instance(name, kind='t3.micro', address=None):
    outside = {'Association': {'PublicIp': address, 'PublicDnsName': '', 'IpOwnerId': 'amazon'}} if address else {}
    return {**instance(name), 'InstanceType': kind, 'SubnetId': 'subnet-closed', 'NetworkInterfaces': [{
        'NetworkInterfaceId': 'eni-' + name, 'VpcId': 'vpc-1', 'SubnetId': 'subnet-closed', 'Groups': [], 'OwnerId': ACCOUNT,
        'PrivateIpAddress': '10.0.1.5', 'PrivateIpAddresses': [], 'Ipv6Addresses': [], **outside}]}


GOOD_INSTANCES = [_instance('i-own')]
BAD_INSTANCES = [_instance('i-public', address='203.0.113.77'), _instance('i-small', 't2.micro'),
                 _instance('i-large', 'g3.8xlarge')]


def _account(groups, acls, instances):
    vpc = {'VpcId': 'vpc-1', 'State': 'available', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'OwnerId': ACCOUNT}
    subnets = [name['SubnetId'] for acl in acls for name in acl['Associations']]
    return {'ec2:DescribeVpcs': {'Vpcs': [vpc]}, 'ec2:DescribeSecurityGroups': in_vpc('SecurityGroups', groups),
            'ec2:DescribeNetworkAcls': in_vpc('NetworkAcls', acls),
            'ec2:DescribeSubnets': in_vpc('Subnets', [subnet(name) for name in subnets]),
            'ec2:DescribeInstances': {'Reservations': [
                {'ReservationId': 'r-1', 'OwnerId': ACCOUNT, 'Groups': [], 'Instances': instances}]}}


def good():
    return _account(GOOD_GROUPS, GOOD_ACLS, GOOD_INSTANCES)


def bad():
    return _account(GOOD_GROUPS + BAD_GROUPS, GOOD_ACLS + BAD_ACLS, GOOD_INSTANCES + BAD_INSTANCES)
