"""An RDS instance snapshot and a cluster snapshot can have the same name. Both are in the report (X-58)."""
from piarun.providers.aws import get_non_provider_id
from tests.contract import adapter_current as scanner
from tests.contract.aws_account import ACCOUNT, REGION, SyntheticAccount
from tests.contract.network_collection import vpc
from tests.contract.test_aws_rds import collect_rds, shared, snapshot


ARN = f'arn:aws:rds:{REGION}:{ACCOUNT}:snapshot:nightly'
CLUSTER_ARN = f'arn:aws:rds:{REGION}:{ACCOUNT}:cluster-snapshot:nightly'
OTHER_ID = get_non_provider_id(ARN)
OF_INSTANCE = snapshot('nightly', DBSnapshotArn=ARN, DBInstanceIdentifier='db', Encrypted=True)
OF_CLUSTER = snapshot('nightly', 'DBClusterSnapshot', DBClusterSnapshotArn=CLUSTER_ARN, DBClusterIdentifier='aurora')
PRIVATE = {'DBClusterSnapshotAttributesResult': {'DBClusterSnapshotAttributes': [
    {'AttributeName': 'restore', 'AttributeValues': []}]}}


def lists(of_instances, of_clusters):
    return {'DescribeDBSnapshots': {'DBSnapshots': of_instances}, 'DescribeDBClusterSnapshots': {'DBClusterSnapshots': of_clusters}}


def test_both_stay_and_the_cluster_snapshot_keeps_its_id():
    """It was the visible one, so a saved exception for the name means it and must not hide the other one."""
    service, region, gaps, _ = collect_rds(**lists([OF_INSTANCE], [OF_CLUSTER]))
    found = region['vpcs']['vpc-1']['snapshots']
    assert {key: (item['id'], item['name'], item['arn'], item['is_cluster']) for key, item in found.items()} == {
        OTHER_ID: (OTHER_ID, 'nightly', ARN, False), 'nightly': ('nightly', 'nightly', CLUSTER_ARN, True)}
    assert service['snapshots_count'] == 2 and gaps == []


def test_only_the_same_vpc_counts():
    """Elsewhere the name is enough, and an ID that was good before does not change."""
    _, region, _, _ = collect_rds(**lists([OF_INSTANCE], [{**OF_CLUSTER, 'VpcId': 'vpc-2'}]))
    assert [list(region['vpcs'][name]['snapshots']) for name in ('vpc-1', 'vpc-2')] == [['nightly'], ['nightly']]


def test_other_snapshots_keep_their_ids():
    _, region, _, _ = collect_rds(**lists([OF_INSTANCE, snapshot('a')], [OF_CLUSTER, snapshot('c', 'DBClusterSnapshot')]))
    assert set(region['vpcs']['vpc-1']['snapshots']) == {OTHER_ID, 'a', 'nightly', 'c'}


def test_without_an_arn_both_stay_too():
    unnamed = {name: value for name, value in OF_INSTANCE.items() if name != 'DBSnapshotArn'}
    _, region, _, _ = collect_rds(**lists([unnamed], [OF_CLUSTER]))
    found = region['vpcs']['vpc-1']['snapshots']
    assert sorted(item['is_cluster'] for item in found.values()) == [False, True] and found['nightly']['is_cluster']
    assert all(key == item['id'] for key, item in found.items())


def test_a_private_cluster_snapshot_does_not_hide_a_public_one(tmp_path):
    answers = {**lists([OF_INSTANCE], [OF_CLUSTER]), 'DescribeDBSnapshotAttributes': shared(),
               'DescribeDBClusterSnapshotAttributes': PRIVATE}
    account = SyntheticAccount({'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1')]},
                                **{'rds:' + name: answer for name, answer in answers.items()}})
    results = scanner.scan_aws(account, ['rds'], tmp_path, ruleset='detailed.json', regions=[REGION]).results()
    finding = results['services']['rds']['findings']['rds-snapshot-public']
    assert finding['flagged_items'] == 1 and OTHER_ID in finding['items'][0]
