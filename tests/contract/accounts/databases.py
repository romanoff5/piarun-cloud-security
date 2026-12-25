"""RDS and Redshift: one careful account, and the same account with one resource for each mistake."""
from tests.contract.aws_account import ACCOUNT, days_ago


SERVICES = ('rds', 'redshift')
CAREFUL = {'BackupRetentionPeriod': 35, 'CACertificateIdentifier': 'rds-ca-rsa2048-g1', 'AutoMinorVersionUpgrade': True,
           'PubliclyAccessible': False, 'MultiAZ': True, 'StorageEncrypted': True, 'Engine': 'postgres'}

GOOD_INSTANCES = {'db-good': {},
                  'db-replica': {'BackupRetentionPeriod': 0, 'ReadReplicaSourceDBInstanceIdentifier': 'db-good'}}
BAD_INSTANCES = {
    'db-nobackup': {'BackupRetentionPeriod': 0}, 'db-shortbackup': {'BackupRetentionPeriod': 7},
    'db-oldca': {'CACertificateIdentifier': 'rds-ca-2019'}, 'db-noupgrade': {'AutoMinorVersionUpgrade': False},
    'db-public': {'PubliclyAccessible': True}, 'db-onezone': {'MultiAZ': False}, 'db-plain': {'StorageEncrypted': False}}
GOOD_SNAPSHOTS, BAD_SNAPSHOTS = {'snap-own': [], 'snap-shared': [ACCOUNT]}, {'snap-public': ['all']}
GOOD_NETWORKS, BAD_NETWORKS = {'group-closed': '10.0.0.0/16'}, {'group-open': '0.0.0.0/0'}

GOOD_CLUSTERS = {'cluster-good': {}}
BAD_CLUSTERS = {'cluster-plain': {'Encrypted': False}, 'cluster-noupgrade': {'AllowVersionUpgrade': False},
                'cluster-public': {'PubliclyAccessible': True}}
SECURE_PARAMETERS = {'require_ssl': 'true', 'enable_user_activity_logging': 'true'}
GOOD_PARAMETERS = {'params-good': {}}
BAD_PARAMETERS = {'params-nossl': {'require_ssl': 'false'}, 'params-nologs': {'enable_user_activity_logging': 'false'}}


def _instance(name, change):
    return {'DBInstanceIdentifier': name, 'DBInstanceArn': f'arn:aws:rds:eu-west-1:{ACCOUNT}:db:{name}',
            'DBInstanceStatus': 'available', 'DBInstanceClass': 'db.t4g.micro', 'InstanceCreateTime': days_ago(90),
            'DBSubnetGroup': {'VpcId': 'vpc-1', 'DBSubnetGroupName': 'subnets'}, 'VpcSecurityGroups': [],
            'DBSecurityGroups': [], 'DBParameterGroups': [], 'Endpoint': {'Address': name + '.example.com', 'Port': 5432},
            'DeletionProtection': True, **CAREFUL, **change}


def _snapshot(kind, name):
    return {f'DB{kind}SnapshotIdentifier': name, f'DB{kind}SnapshotArn': f'arn:aws:rds:eu-west-1:{ACCOUNT}:snapshot:{name}',
            'VpcId': 'vpc-1', 'Status': 'available', 'SnapshotCreateTime': days_ago(9), 'SnapshotType': 'manual'}


def _snapshot_answers(snapshots):
    """Snapshots of instances, and the same snapshots of clusters with the prefix "c"."""
    def sharing(kind):
        def answer(request):
            name = request[f'DB{kind}SnapshotIdentifier']
            values = [{'AttributeName': 'restore', 'AttributeValues': snapshots[name.removeprefix('c')]}]
            return {f'DB{kind}SnapshotAttributesResult': {
                f'DB{kind}SnapshotIdentifier': name, f'DB{kind}SnapshotAttributes': values}}

        return answer

    return {'rds:DescribeDBSnapshots': {'DBSnapshots': [_snapshot('', name) for name in snapshots]},
            'rds:DescribeDBClusterSnapshots': {'DBClusterSnapshots': [_snapshot('Cluster', 'c' + name) for name in snapshots]},
            'rds:DescribeDBSnapshotAttributes': sharing(''), 'rds:DescribeDBClusterSnapshotAttributes': sharing('Cluster')}


def _cluster(name, change):
    return {'ClusterIdentifier': name, 'VpcId': 'vpc-1', 'ClusterStatus': 'available', 'NodeType': 'ra3.large',
            'ClusterCreateTime': days_ago(90), 'Encrypted': True, 'AllowVersionUpgrade': True, 'PubliclyAccessible': False,
            'NumberOfNodes': 2, 'Endpoint': {'Address': name + '.example.com', 'Port': 5439},
            'VpcSecurityGroups': [], 'ClusterSecurityGroups': [], 'ClusterParameterGroups': [], **change}


def _parameter_answers(groups):
    listing = [{'ParameterGroupName': name, 'ParameterGroupFamily': 'redshift-1.0', 'Description': 'synthetic', 'Tags': []}
               for name in groups]
    listing.append({'ParameterGroupName': 'default.redshift-1.0', 'ParameterGroupFamily': 'redshift-1.0', 'Tags': [],
                    'Description': 'Default parameter group for redshift-1.0'})

    def values(request):
        name = request['ParameterGroupName']
        parameters = {**SECURE_PARAMETERS, **groups[name]} if name in groups else dict.fromkeys(SECURE_PARAMETERS, 'false')
        return {'Parameters': [
            {'ParameterName': key, 'ParameterValue': value, 'Source': 'user'} for key, value in parameters.items()]}

    return {'redshift:DescribeClusterParameterGroups': {'ParameterGroups': listing},
            'redshift:DescribeClusterParameters': values}


def _account(instances, snapshots, networks, clusters, parameters):
    vpc = {'VpcId': 'vpc-1', 'State': 'available', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'OwnerId': ACCOUNT}
    ranges = {name: [{'CIDRIP': network, 'Status': 'authorized'}] for name, network in networks.items()}
    return {
        'ec2:DescribeVpcs': {'Vpcs': [vpc]}, **_snapshot_answers(snapshots), **_parameter_answers(parameters),
        'rds:DescribeDBInstances': {'DBInstances': [_instance(name, change) for name, change in instances.items()]},
        'rds:DescribeDBSecurityGroups': {'DBSecurityGroups': [
            {'DBSecurityGroupName': name, 'DBSecurityGroupArn': f'arn:aws:rds:eu-west-1:{ACCOUNT}:secgrp:{name}',
             'OwnerId': ACCOUNT, 'DBSecurityGroupDescription': 'synthetic', 'EC2SecurityGroups': [], 'IPRanges': values}
            for name, values in ranges.items()]},
        'redshift:DescribeClusters': {'Clusters': [_cluster(name, change) for name, change in clusters.items()]},
        'redshift:DescribeClusterSecurityGroups': {'ClusterSecurityGroups': [
            {'ClusterSecurityGroupName': name, 'Description': 'synthetic', 'EC2SecurityGroups': [], 'IPRanges': values}
            for name, values in ranges.items()]},
    }


def good():
    return _account(GOOD_INSTANCES, GOOD_SNAPSHOTS, GOOD_NETWORKS, GOOD_CLUSTERS, GOOD_PARAMETERS)


def bad():
    return _account({**GOOD_INSTANCES, **BAD_INSTANCES}, {**GOOD_SNAPSHOTS, **BAD_SNAPSHOTS},
                    {**GOOD_NETWORKS, **BAD_NETWORKS}, {**GOOD_CLUSTERS, **BAD_CLUSTERS},
                    {**GOOD_PARAMETERS, **BAD_PARAMETERS})
