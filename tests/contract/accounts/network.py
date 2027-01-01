"""EC2 and VPC: one careful account, and the same account with one resource for each mistake."""
from tests.contract.accounts.ec2_api import (
    ANYWHERE, ANYWHERE_V6, image, in_vpc, instance, interface, network_acl, peering, permission, security_group, sharing,
    snapshot, subnet, user_data, volume)
from tests.contract.aws_account import ACCOUNT, days_ago


SERVICES = ('ec2', 'vpc', 'emr', 'codebuild', 'awslambda')  # A group is unused only if all of them were read.
AWS_RANGE = '3.5.140.0/22'  # An address range of AWS, https://ip-ranges.amazonaws.com/ip-ranges.json
CLOSED_ACL = ((100, 'allow', 443),)
OPEN_ACL = ((100, 'allow'),)

GOOD_GROUPS = [
    security_group('sg-default1', [], name='default', outgoing=()),
    security_group('sg-web', [permission('tcp', 443, source=ANYWHERE), permission('tcp', 443, source=ANYWHERE_V6)]),
    security_group('sg-inside', [permission('tcp', 5432), permission('tcp', 22), permission('udp', 53),
                                 permission('icmp', 8, 0), permission('tcp', 8443, source='sg-web')]),
]
OPEN_TCP = {'ssh': 22, 'smtp': 25, 'mysql': 3306, 'mongo': 27017, 'mssql': 1433, 'oracle': 1521, 'postgres': 5432,
            'rdp': 3389, 'nfs': 2049, 'other': 8080}
BAD_GROUPS = [
    *[security_group('sg-' + name, [permission('tcp', port, source=ANYWHERE)]) for name, port in OPEN_TCP.items()],
    security_group('sg-sshv6', [permission('tcp', 22, source=ANYWHERE_V6)]),
    security_group('sg-dns', [permission('udp', 53, source=ANYWHERE)]),
    security_group('sg-snmp', [permission('udp', 161, source=ANYWHERE)]),
    security_group('sg-ping', [permission('icmp', -1, -1, source=ANYWHERE)]),
    security_group('sg-pingv6', [permission('icmpv6', -1, -1, source=ANYWHERE_V6)]),
    security_group('sg-ftp', [permission('tcp', 21)]),
    security_group('sg-telnet', [permission('tcp', 23)]),
    security_group('sg-range', [permission('tcp', 8000, 8100)]),
    security_group('sg-openrange', [permission('tcp', 20, 25, source=ANYWHERE)]),
    security_group('sg-everything', [permission('-1', source=ANYWHERE)]),
    security_group('sg-everyport', [permission('tcp', 0, 65535)]),
    security_group('sg-self', [permission('-1', source='sg-self')]),
    security_group('sg-aws', [permission('tcp', 443, source=AWS_RANGE)]),
    security_group('sg-unused', [permission('tcp', 443)]),
    security_group('sg-default2', [permission('-1', source='sg-default2')], vpc='vpc-2', name='default'),
]
GOOD_ACLS = [network_acl('acl-default1', ['subnet-1'], *CLOSED_ACL, default=True),
             network_acl('acl-closed', ['subnet-2', 'subnet-nolog'], *CLOSED_ACL)]
BAD_ACLS = [
    network_acl('acl-newdefault', ['subnet-newdefault'], *OPEN_ACL, default=True),
    network_acl('acl-open', ['subnet-open'], *OPEN_ACL, (200, 'allow', 443)),
    network_acl('acl-denyone', ['subnet-denyone'], (50, 'deny', 23), *OPEN_ACL),
    network_acl('acl-unused', [], *CLOSED_ACL),
]
GOOD_SUBNETS = ['subnet-1', 'subnet-2']
BAD_SUBNETS = ['subnet-newdefault', 'subnet-open', 'subnet-denyone', 'subnet-nolog']
START_SCRIPT = '#!/bin/bash\nyum install -y httpd\n'
SYNTHETIC_PASSWORD = 'synthetic-Pa55'
SCRIPTS = {'i-own': START_SCRIPT, 'i-password': f'{START_SCRIPT}password={SYNTHETIC_PASSWORD}\n',
           'i-dbpassword': f'{START_SCRIPT}export DB_PASSWORD={SYNTHETIC_PASSWORD}\n'}


def _flow_log(subnet_id):
    return {'FlowLogId': 'fl-' + subnet_id, 'ResourceId': subnet_id, 'FlowLogStatus': 'ACTIVE', 'TrafficType': 'ALL',
            'LogDestinationType': 'cloud-watch-logs', 'CreationTime': days_ago(50)}


def _account(groups, acls, subnets, connections, disks):
    vpcs = [{'VpcId': name, 'State': 'available', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'OwnerId': ACCOUNT}
            for name in ('vpc-1', 'vpc-2')]
    used = [group for group in groups if group['GroupId'] != 'sg-unused']
    return {
        'codebuild:ListProjects': {'projects': ['plain']},
        'codebuild:BatchGetProjects': {'projects': [{'name': 'plain', 'arn': 'plain'}]},
        'ec2:DescribeVpcs': {'Vpcs': vpcs},
        'ec2:DescribeSecurityGroups': in_vpc('SecurityGroups', groups),
        'ec2:DescribeNetworkInterfaces': in_vpc('NetworkInterfaces', [interface(group) for group in used]),
        'ec2:DescribeNetworkAcls': in_vpc('NetworkAcls', acls),
        'ec2:DescribeSubnets': in_vpc('Subnets', [subnet(name) for name in subnets]),
        'ec2:DescribeFlowLogs': {'FlowLogs': [_flow_log(name) for name in subnets if name != 'subnet-nolog']},
        'ec2:DescribeVpcPeeringConnections': {'VpcPeeringConnections': [connection for connection, _ in connections]},
        'ec2:DescribeRouteTables': in_vpc('RouteTables', [table for _, table in connections]),
        **disks,
    }


def _disks(encrypted_by_default, suffixes, public_snapshots=(), scripts=None):
    """Images, volumes, snapshots and instances. "own" is the careful one."""
    names = list(scripts or {'i-own': START_SCRIPT})
    reservation = {'ReservationId': 'r-1', 'OwnerId': ACCOUNT, 'Groups': [], 'Instances': [instance(name) for name in names]}
    return {
        'ec2:DescribeInstances': lambda request: {'Reservations': (
            [reservation] if ['vpc-2'] not in [rule['Values'] for rule in request.get('Filters', [])] else [])},
        'ec2:DescribeInstanceAttribute': user_data(scripts or {'i-own': START_SCRIPT}),
        'ec2:DescribeImages': {'Images': [image('ami-' + name, public=name == 'public') for name in suffixes]},
        'ec2:DescribeVolumes': {'Volumes': [volume('vol-' + name, encrypted=name != 'plain') for name in suffixes]},
        'ec2:DescribeSnapshots': {'Snapshots': [snapshot('snap-' + name, encrypted=name != 'plain') for name in suffixes]},
        'ec2:DescribeSnapshotAttribute': sharing(public_snapshots),
        'ec2:GetEbsEncryptionByDefault': {'EbsEncryptionByDefault': encrypted_by_default},
    }


def good():
    return _account(GOOD_GROUPS, GOOD_ACLS, GOOD_SUBNETS, [peering('pcx-narrow', '10.9.1.0/24')], _disks(True, ['own']))


def bad():
    return _account(GOOD_GROUPS + BAD_GROUPS, GOOD_ACLS + BAD_ACLS, GOOD_SUBNETS + BAD_SUBNETS,
                    [peering('pcx-narrow', '10.9.1.0/24'), peering('pcx-whole', '10.9.0.0/16')],
                    _disks(False, ['own', 'plain', 'public'], ['snap-public'], SCRIPTS))
