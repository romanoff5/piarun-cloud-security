"""A refused detail costs nothing but itself: the resource stays, with its identifiers, and no rule passes because of it (X-45)."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import messaging
from tests.contract.aws_account import ACCOUNT, NOW, REGION, SyntheticAccount
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import vpc


def arn(service, name):
    return f'arn:aws:{service}:{REGION}:{ACCOUNT}:{name}'


CLUSTER = {'Id': 'j-1', 'Name': 'jobs', 'ClusterArn': arn('elasticmapreduce', 'cluster/j-1'), 'Status': {'State': 'WAITING'}}
TABLE = {'TableName': 'orders', 'TableId': 'id-1', 'TableArn': arn('dynamodb', 'table/orders'), 'TableStatus': 'ACTIVE'}
CACHE = {'CacheClusterId': 'cache', 'CacheSubnetGroupName': 'net', 'SecurityGroups': [{'SecurityGroupId': 'sg-1'}]}
GROUP = {'GroupId': 'sg-1', 'GroupName': 'g', 'Description': 'd', 'OwnerId': ACCOUNT, 'VpcId': 'vpc-1', 'IpPermissions': [],
         'IpPermissionsEgress': []}
OTHERS = {
    'codebuild:ListProjects': {'projects': ['build']},
    'codebuild:BatchGetProjects': {'projects': [{'name': 'build', 'arn': arn('codebuild', 'project/build')}]},
    'emr:ListClusters': {'Clusters': [CLUSTER]},
    'emr:DescribeCluster': {'Cluster': {**CLUSTER, 'Ec2InstanceAttributes': {'EmrManagedMasterSecurityGroup': 'sg-1'}}},
    'dynamodb:ListTables': {'TableNames': ['orders']}, 'dynamodb:DescribeTable': {'Table': TABLE},
    'dynamodb:DescribeContinuousBackups': {'ContinuousBackupsDescription': {'ContinuousBackupsStatus': 'ENABLED'}},
    'dynamodb:ListTagsOfResource': {'Tags': [{'Key': 'team', 'Value': 'data'}]},
    'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1'), vpc('vpc-2')]},
    'ec2:DescribeSecurityGroups': lambda request: {'SecurityGroups': [
        GROUP] if request['Filters'][0]['Values'] == ['vpc-1'] else []},
    'elasticache:DescribeCacheClusters': {'CacheClusters': [CACHE]},
    'elasticache:DescribeCacheSubnetGroups': {'CacheSubnetGroups': [{'CacheSubnetGroupName': 'net', 'VpcId': 'vpc-1'}]}}


def scan(tmp_path, services, **change):
    """The results for an account with everything above, apart from the change."""
    answers = {**messaging.bad(), **OTHERS, **{name.replace('__', ':'): answer for name, answer in change.items()}}
    return scanner.scan_aws(
        SyntheticAccount(answers), services, tmp_path, ruleset='detailed.json', regions=[REGION]).results()


def resources(results, service, *path):
    found = results['services'][service]['regions'][REGION]
    for name in path:
        found = found[name]
    return found


@pytest.mark.parametrize('service, kind, operation', [
    ('acm', 'certificates', 'DescribeCertificate'), ('ses', 'identities', 'GetIdentityDkimAttributes'),
    ('sqs', 'queues', 'GetQueueAttributes'), ('codebuild', 'build_projects', 'BatchGetProjects'),
    ('dynamodb', 'tables', 'DescribeTable')])
@pytest.mark.parametrize('problem', [denied(), error('Throttling')], ids=['refused', 'throttled'])
def test_the_resource_stays_and_no_rule_passes(tmp_path, service, kind, operation, problem):
    whole = scan(tmp_path / 'whole', [service])
    refused = scan(tmp_path / 'refused', [service], **{f'{service}__{operation}': problem})
    known, left = (resources(results, service, kind) for results in (whole, refused))
    assert sorted((item['name'], item['arn']) for item in left.values()) == sorted(
        (item['name'], item['arn']) for item in known.values()) and known
    assert {item['details_collection_status'] for item in left.values()} == {'failed'}
    assert not any('details_collection_status' in item for item in known.values())
    assert [gap for gap in refused['collection_status']['issues'] if gap['scope'] == service]
    assert not [gap for gap in refused['collection_status']['issues'] if gap['scope'] == 'assessment']
    before, after = (results['services'][service]['findings'] for results in (whole, refused))
    for rule, finding in after.items():
        assert set(finding['items']) <= set(before[rule]['items']), rule
        assert len(finding['items']) == len(before[rule]['items']) or finding['assessment_status'] == 'incomplete', rule


def test_policies_of_an_identity_are_judged_although_dkim_is_refused(tmp_path):
    refused = scan(tmp_path, ['ses'], ses__GetIdentityDkimAttributes=denied())['services']['ses']['findings']
    assert refused['ses-identity-dkim-not-enabled']['flagged_items'] == 0
    assert any(finding['flagged_items'] for rule, finding in refused.items() if rule.startswith('ses-identity-world'))


def test_the_list_of_certificates_replaces_what_is_refused(tmp_path):
    """Names from the list count only if they are all there: with a part of them, a host could look uncovered."""
    listed = {'CertificateArn': arn('acm', 'certificate/1'), 'DomainName': 'example.com', 'NotAfter': NOW, 'Type': 'IMPORTED',
              'SubjectAlternativeNameSummaries': ['example.com'], 'KeyUsages': ['DIGITAL_SIGNATURE']}
    for more in (False, True):
        results = scan(tmp_path / str(more), ['acm'], acm__DescribeCertificate=denied(), acm__ListCertificates={
            'CertificateSummaryList': [{**listed, 'HasAdditionalSubjectAlternativeNames': more}]})
        found, = resources(results, 'acm', 'certificates').values()
        assert found.get('SubjectAlternativeNames') == (None if more else ['example.com'])
        assert found['KeyUsages'] == [{'Name': 'DIGITAL_SIGNATURE'}] and found['Type'] == 'IMPORTED'
        assert found['renewal_review_status'] == 'unknown'  # Nobody said whether it is in use.


def test_a_cluster_of_emr_without_details_has_no_known_vpc(tmp_path):
    services = ['ec2', 'emr', 'vpc']
    assert list(resources(scan(tmp_path / 'whole', services), 'emr', 'vpcs')) == ['vpc-1']
    refused = scan(tmp_path / 'refused', services, emr__DescribeCluster=denied())
    assert resources(refused, 'emr', 'vpcs', 'EMR-UNKNOWN-VPC', 'clusters', 'j-1')['name'] == 'jobs'
    assert resources(refused, 'emr', 'clusters_count') == 1


def test_backups_of_a_table_are_known_although_its_description_is_refused(tmp_path):
    recovery = {'ContinuousBackupsDescription': {'ContinuousBackupsStatus': 'ENABLED', 'PointInTimeRecoveryDescription': {
        'PointInTimeRecoveryStatus': 'DISABLED'}}}
    results = scan(tmp_path, ['dynamodb'], dynamodb__DescribeTable=denied(), dynamodb__DescribeContinuousBackups=recovery)
    found, = resources(results, 'dynamodb', 'tables').values()
    assert (found['automatic_backups_enabled'], found['sse_enabled'], found['table_status']) == (False, None, None)


@pytest.mark.parametrize('problem', [denied(), error('Throttling')], ids=['refused', 'throttled'])
def test_the_security_groups_name_the_vpc_of_a_cache(tmp_path, problem):
    """One that has no group in a VPC of the account is missing, with the gap."""
    whole = scan(tmp_path / 'whole', ['elasticache'])
    lost = {**CACHE, 'CacheClusterId': 'lost', 'SecurityGroups': [{'SecurityGroupId': 'sg-2'}]}
    refused = scan(tmp_path / 'refused', ['elasticache'], elasticache__DescribeCacheSubnetGroups=problem,
                   elasticache__DescribeCacheClusters={'CacheClusters': [lost, CACHE]})
    before, after = (resources(results, 'elasticache', 'vpcs') for results in (whole, refused))
    assert after['vpc-1']['clusters'] == before['vpc-1']['clusters'] and len(after['vpc-1']['clusters']) == 1
    assert after['vpc-2']['clusters'] == {}
    assert {gap['scope'] for gap in refused['collection_status']['issues'] if gap['status'] != 'partial'} == {'elasticache'}


def test_a_deleted_table_is_left_out(tmp_path):
    results = scan(tmp_path, ['dynamodb'], dynamodb__DescribeTable=error('ResourceNotFoundException'))
    assert resources(results, 'dynamodb', 'tables') == {}
    assert not [gap for gap in results['collection_status']['issues'] if gap['scope'] in ('dynamodb', 'assessment')]


def test_a_deleted_queue_is_left_out(tmp_path):
    results = scan(tmp_path, ['sqs'], sqs__GetQueueAttributes=error('AWS.SimpleQueueService.NonExistentQueue'))
    assert resources(results, 'sqs', 'queues') == {}
