"""An account of any size: a sixth each of six kinds of resources, and every tenth resource has the mistake."""
from tests.contract.accounts import databases, ec2_api


SERVICES = ('ec2', 'vpc', 'rds')
KINDS = 6


def answers(resources):
    names = [f'{number:05}' for number in range(resources // KINDS)]
    wrong = set(names[::10])
    groups = [ec2_api.security_group('sg-' + name, [
        ec2_api.permission('tcp', 22, source=ec2_api.ANYWHERE if name in wrong else ec2_api.INSIDE)]) for name in names]
    instances = [ec2_api.instance('i-' + name) for name in names]
    return {
        **databases.good(),
        'ec2:DescribeSubnets': ec2_api.in_vpc('Subnets', [ec2_api.subnet('subnet-1')]),
        'ec2:DescribeSecurityGroups': ec2_api.in_vpc('SecurityGroups', groups),
        'ec2:DescribeNetworkInterfaces': ec2_api.in_vpc('NetworkInterfaces', [ec2_api.interface(group) for group in groups]),
        'ec2:DescribeInstances': {'Reservations': [
            {'ReservationId': 'r-1', 'OwnerId': ec2_api.ACCOUNT, 'Instances': instances}]},
        'rds:DescribeDBInstances': {'DBInstances': [
            databases.instance('db-' + name, {'StorageEncrypted': name not in wrong}) for name in names]},
        'ec2:DescribeVolumes': {'Volumes': [ec2_api.volume('vol-' + name, encrypted=name not in wrong) for name in names]},
        'ec2:DescribeSnapshots': {'Snapshots': [
            ec2_api.snapshot('snap-' + name, encrypted=name not in wrong) for name in names]},
    }
