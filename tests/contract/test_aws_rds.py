"""RDS as its collector delivers it, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged, vpc
from tests.contract.test_aws_elb import identifier

THROTTLED = error('Throttling')


def arn(kind, name):
    return f'arn:aws:rds:{REGION}:{ACCOUNT}:{kind}:{name}'


def instance(name, vpc_id='vpc-1', **change):
    return {'DBInstanceIdentifier': name, 'DBInstanceArn': arn('db', name), 'Engine': 'postgres', 'MultiAZ': False,
            'StorageEncrypted': True, 'BackupRetentionPeriod': 7, 'DBSubnetGroup': {'VpcId': vpc_id}, **change}


def snapshot(name, kind='DBSnapshot', **change):
    return {kind + 'Identifier': name, kind + 'Arn': arn('snapshot', name), 'VpcId': 'vpc-1', 'SnapshotCreateTime': NOW, **change}


def shared(kind='DBSnapshot'):
    return {kind + 'AttributesResult': {kind + 'Attributes': [{'AttributeName': 'restore', 'AttributeValues': ['all']}]}}


def collect_rds(vpcs=(vpc('vpc-1'), vpc('vpc-2')), **answers):
    """(the service, the Region, gaps, account)"""
    every = {'ListTagsForResource': {'TagList': [{'Key': 'team', 'Value': 'data'}]}, 'DescribeDBSnapshotAttributes': shared(),
             'DescribeDBClusterSnapshotAttributes': shared('DBClusterSnapshot'), **answers}
    service, gaps, account = collect('rds', {'rds:' + name: answer for name, answer in every.items()}, vpcs=list(vpcs))
    return service, service['regions'][REGION], gaps, account


def names(region, kind):
    return {name: [item['name'] for item in found[kind].values()] for name, found in region['vpcs'].items()}


def test_an_instance_is_in_the_vpc_of_its_subnet_group():
    _, region, gaps, account = collect_rds(DescribeDBInstances={'DBInstances': [
        instance('one', IAMDatabaseAuthenticationEnabled=True), instance('two', 'vpc-2', ReadReplicaSourceDBInstanceIdentifier='one')]})
    assert gaps == [] and account.messages == 0 and names(region, 'instances') == {'vpc-1': ['one'], 'vpc-2': ['two']}
    assert account.requests['rds:DescribeDBInstances'] == 1  # Once for the Region, however many VPCs it has.
    found = region['vpcs']['vpc-1']['instances'][identifier('one')]
    known = {'name': 'one', 'Engine': 'postgres', 'MultiAZ': False, 'StorageEncrypted': True, 'BackupRetentionPeriod': 7,
             'IAMDatabaseAuthenticationEnabled': True, 'Tags': {'team': 'data'}, 'is_cluster_member': False,
             'is_read_replica': False, 'arn': arn('db', 'one'), 'DBClusterIdentifier': None}
    assert {name: found[name] for name in known} == known
    unknown = ('InstanceCreateTime', 'DBInstanceStatus', 'AutoMinorVersionUpgrade', 'DBInstanceClass', 'Endpoint',
               'PubliclyAccessible', 'StorageEncryptionType', 'DeletionProtection', 'VpcSecurityGroups', 'DBSecurityGroups',
               'DBParameterGroups',
               'EnhancedMonitoringResourceArn', 'CACertificateIdentifier', 'MonitoringInterval', 'MonitoringRoleArn',
               'PerformanceInsightsEnabled', 'DatabaseInsightsMode')
    assert {name: found[name] for name in unknown} == dict.fromkeys(unknown)
    assert region['vpcs']['vpc-2']['instances'][identifier('two')]['is_read_replica'] is True


def test_a_member_of_a_cluster_has_the_zones_of_the_cluster():
    def clusters(request):
        zones = {'MultiAZ': True} if request.get('DBClusterIdentifier') == 'aurora' else {}
        return {'DBClusters': [{'DBClusterIdentifier': 'aurora', **zones}]}
    _, region, _, _ = collect_rds(DescribeDBClusters=clusters, DescribeDBInstances={'DBInstances': [
        instance('one', DBClusterIdentifier='aurora'), instance('two', DBClusterIdentifier='other')]})
    one, two = region['vpcs']['vpc-1']['instances'].values()
    assert (one['MultiAZ'], one['is_cluster_member'], one['DBClusterIdentifier']) == (True, True, 'aurora')
    assert two['MultiAZ'] is False


def test_snapshots_of_instances_and_clusters_with_the_accounts_that_can_restore_them():
    _, region, gaps, account = collect_rds(
        DescribeDBSnapshots={'DBSnapshots': [snapshot('one', DBInstanceIdentifier='db', Encrypted=True)]},
        DescribeDBClusterSnapshots={'DBClusterSnapshots': [
            snapshot('two', 'DBClusterSnapshot', DBClusterIdentifier='aurora', StorageEncrypted=False)]})
    assert gaps == [] and account.requests['rds:DescribeDBSnapshots'] == 1
    everyone = [{'AttributeName': 'restore', 'AttributeValues': ['all']}]
    common = {'vpc_id': 'vpc-1', 'attributes': everyone, 'attributes_collection_status': 'complete', 'SnapshotCreateTime': NOW,
              'OptionGroupName': None}
    assert region['vpcs']['vpc-1']['snapshots'] == {
        'one': {**common, 'id': 'one', 'name': 'one', 'arn': arn('snapshot', 'one'), 'is_cluster': False,
                'DBInstanceIdentifier': 'db', 'Encrypted': True},
        'two': {**common, 'id': 'two', 'name': 'two', 'arn': arn('snapshot', 'two'), 'is_cluster': True,
                'DBInstanceIdentifier': None, 'DBClusterIdentifier': 'aurora', 'Encrypted': False}}


@pytest.mark.parametrize('operation, reason', [
    ('DescribeDBSnapshotAttributes', 'DescribeSnapshotAttributesIncomplete'),
    ('DescribeDBClusterSnapshotAttributes', 'DescribeClusterSnapshotAttributesIncomplete')])
def test_refused_attributes_of_a_snapshot_are_unknown(operation, reason):
    _, region, gaps, account = collect_rds(**{
        'DescribeDBSnapshots': {'DBSnapshots': [snapshot('one')]},
        'DescribeDBClusterSnapshots': {'DBClusterSnapshots': [snapshot('two', 'DBClusterSnapshot')]}, operation: denied()})
    states = {name: item['attributes_collection_status'] for name, item in region['vpcs']['vpc-1']['snapshots'].items()}
    refused = 'one' if operation == 'DescribeDBSnapshotAttributes' else 'two'
    assert states == {'one': 'complete', 'two': 'complete', refused: 'failed'}
    assert gaps == [('partial', 'rds', reason, None)] and account.messages == 1


def test_groups():
    _, region, gaps, _ = collect_rds(
        DescribeDBSubnetGroups={'DBSubnetGroups': [
            {'DBSubnetGroupName': 'net', 'DBSubnetGroupArn': arn('subgrp', 'net'), 'VpcId': 'vpc-2', 'Subnets': []}]},
        DescribeDBSecurityGroups={'DBSecurityGroups': [
            {'DBSecurityGroupName': 'sg', 'DBSecurityGroupArn': arn('secgrp', 'sg'), 'IPRanges': []}]},
        DescribeDBParameterGroups={'DBParameterGroups': [
            {'DBParameterGroupName': 'pg', 'DBParameterGroupArn': arn('pg', 'pg'), 'DBParameterGroupFamily': 'postgres17'}]},
        DescribeDBParameters={'Parameters': [
            {'ParameterName': 'rds.force_ssl', 'ParameterValue': '0', 'IsModifiable': True},
            {'ParameterName': 'fixed', 'IsModifiable': False}]})
    assert gaps == [] and region['vpcs']['vpc-1']['subnet_groups'] == {}
    assert region['vpcs']['vpc-2']['subnet_groups'] == {identifier('net'): {
        'name': 'net', 'DBSubnetGroupName': 'net', 'ARN': arn('subgrp', 'net'), 'VpcId': 'vpc-2', 'Subnets': []}}
    assert region['security_groups'] == {identifier('sg'): {'name': 'sg', 'arn': arn('secgrp', 'sg'), 'IPRanges': []}}
    assert region['parameter_groups'] == {identifier('pg'): {
        'name': 'pg', 'arn': arn('pg', 'pg'), 'DBParameterGroupFamily': 'postgres17',
        'parameters': {'rds.force_ssl': {'ParameterValue': '0', 'IsModifiable': True}}}}


def test_numbers_of_the_region_and_the_service():
    service, region, _, _ = collect_rds(
        DescribeDBInstances={'DBInstances': [instance('one'), instance('two', 'vpc-2')]},
        DescribeDBSnapshots={'DBSnapshots': [snapshot('one')]},
        DescribeEventSubscriptions={'EventSubscriptionsList': [{'CustSubscriptionId': 'all'}]},
        DescribeDBProxies={'DBProxies': [{'DBProxyName': 'p', 'DBProxyArn': arn('db-proxy', 'p'), 'RequireTLS': True}]})
    for place in (service, region):
        assert (place['instances_count'], place['snapshots_count'], place['subnet_groups_count'], place['proxies_count']) == (
            2, 1, 0, 1)
    assert region['event_subscriptions'] == [{'CustSubscriptionId': 'all'}]
    assert region['event_subscriptions_inventory_status'] == region['proxies_inventory_status'] == 'complete'


@pytest.mark.parametrize('operation, empty', [
    ('DescribeDBProxies', 'proxies'), ('DescribeEventSubscriptions', 'event_subscriptions')])
def test_a_refused_census_is_no_empty_one(operation, empty):
    _, region, gaps, _ = collect_rds(**{operation: denied()})
    assert not region[empty] and region[empty + '_inventory_status'] == ('unknown' if empty == 'proxies' else 'partial')
    assert ('partial', 'rds', operation + 'Incomplete', None) in gaps


@pytest.mark.parametrize('operation, reason', [(name, name + 'Incomplete') for name in (
    'DescribeDBInstances', 'DescribeDBSnapshots', 'DescribeDBSubnetGroups', 'DescribeDBParameterGroups',
    'DescribeDBSecurityGroups')])
def test_a_list_that_cannot_be_read_is_a_gap(operation, reason):
    _, _, gaps, account = collect_rds(**{operation: denied()})
    assert gaps == [('denied', 'rds', 'AccessDenied', REGION)] and account.messages == 1
    _, _, gaps, account = collect_rds(**{operation: THROTTLED})
    assert set(gaps) == {('partial', 'rds', reason, None)} and account.messages


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('DBInstances', ('Marker', 'Marker'), [instance('one')], [instance('two')])
    _, region, gaps, _ = collect_rds(DescribeDBInstances=pages)
    assert gaps == [] and names(region, 'instances')['vpc-1'] == ['one', 'two']
    _, region, gaps, _ = collect_rds(DescribeDBInstances=broken_later(pages, 'Marker', THROTTLED))
    assert names(region, 'instances')['vpc-1'] == ['one']
    assert gaps == [('failed', 'rds', 'DescribeDBInstancesThrottling', REGION)]


@pytest.mark.parametrize('problem, tags, gaps', [
    (denied(), None, [('partial', 'rds', 'ListDBInstanceTagsIncomplete', None)]), (error('NoSuchTagSet'), None, [])])
def test_refused_tags_keep_the_instance(problem, tags, gaps):
    _, region, found, _ = collect_rds(DescribeDBInstances={'DBInstances': [instance('one')]}, ListTagsForResource=problem)
    item, = region['vpcs']['vpc-1']['instances'].values()
    assert item['Tags'] is tags and item['name'] == 'one' and found == gaps


@pytest.mark.parametrize('problem', [denied(), THROTTLED])
def test_a_parameter_group_whose_parameters_cannot_be_read_costs_no_other_group(problem):
    def parameters(request):
        if request['DBParameterGroupName'] == 'one':
            raise problem
        return {'Parameters': [{'ParameterName': 'p', 'IsModifiable': True}]}
    _, region, gaps, account = collect_rds(DescribeDBParameters=parameters, DescribeDBParameterGroups={'DBParameterGroups': [
        {'DBParameterGroupName': name, 'DBParameterGroupArn': arn('pg', name)} for name in ('one', 'two')]})
    assert {item['name']: list(item['parameters']) for item in region['parameter_groups'].values()} == {'one': [], 'two': ['p']}
    assert len(gaps) == 1 and account.messages == 1


@pytest.mark.parametrize('kind, other', [('DBSnapshot', 'DBClusterSnapshot'), ('DBClusterSnapshot', 'DBSnapshot')])
@pytest.mark.parametrize('problem', [denied(), THROTTLED])
def test_a_list_of_snapshots_that_fails_does_not_cost_the_other(problem, kind, other):
    _, region, gaps, account = collect_rds(**{
        f'Describe{kind}s': problem, f'Describe{other}s': {f'{other}s': [snapshot('left', other)]}})
    assert [item['name'] for item in region['vpcs']['vpc-1']['snapshots'].values()] == ['left']
    assert gaps and account.messages  # A refusal and a failure have different reasons.


def test_a_refused_cluster_keeps_what_the_instance_says():
    _, region, gaps, _ = collect_rds(DescribeDBClusters=denied(), DescribeDBInstances={'DBInstances': [
        instance('one', DBClusterIdentifier='aurora')]})
    item, = region['vpcs']['vpc-1']['instances'].values()
    assert item['MultiAZ'] is False and ('partial', 'rds', 'DescribeClusterMemberIncomplete', None) in gaps
