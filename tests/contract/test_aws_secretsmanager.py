"""Metadata of secrets as their collector delivers them. No request asks for a value."""
import json

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, OTHER_ACCOUNT, REGION, days_ago
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

PARTNER = {'Statement': [{'Effect': 'Allow', 'Principal': {'AWS': OTHER_ACCOUNT}, 'Action': 'secretsmanager:*', 'Resource': '*'}]}
DATES = {name: days_ago(number) for number, name in enumerate(
    ('LastChangedDate', 'LastAccessedDate', 'LastRotatedDate', 'NextRotationDate', 'CreatedDate'), 1)}


def arn(name):
    return f'arn:aws:secretsmanager:{REGION}:{ACCOUNT}:secret:{name}-AbCdEf'


def entry(name):
    return {'ARN': arn(name), 'Name': name}


def details(request):
    return {'ARN': request['SecretId'], 'CreatedDate': days_ago(5)}


def collect_secrets(*names, **answers):
    """({name: secret}, gaps, account)"""
    every = {'ListSecrets': {'SecretList': [entry(name) for name in names]}, 'DescribeSecret': details,
             'GetResourcePolicy': lambda request: {'ARN': request['SecretId']}, **answers}
    service, gaps, account = collect('secretsmanager', {'secretsmanager:' + name: answer for name, answer in every.items()})
    found = service['regions'][REGION]['secrets']
    assert all(key == item['id'] == get_non_provider_id(item['arn']) for key, item in found.items())
    assert {name.split(':')[1] for name in account.requests if name.startswith('secretsmanager:')} <= {
        'ListSecrets', 'DescribeSecret', 'GetResourcePolicy'}
    return {item['name']: item for item in found.values()}, gaps, account


def test_every_field_of_a_secret():
    replicas, stages = [{'Region': 'eu-central-1', 'Status': 'InSync'}], {'0' * 32: ['AWSCURRENT']}
    tags = [{'Key': 'team', 'Value': 'data'}]
    found, gaps, account = collect_secrets(
        'db', GetResourcePolicy={'ResourcePolicy': json.dumps(PARTNER)}, DescribeSecret=lambda request: {
            'ARN': request['SecretId'], 'Name': 'db', 'Description': 'd', 'KmsKeyId': 'alias/mine', 'RotationEnabled': True,
            'RotationLambdaARN': 'arn:lambda', 'OwningService': 'rds', 'PrimaryRegion': REGION, 'ReplicationStatus': replicas, 'Tags': tags,
            'VersionIdsToStages': stages, 'RotationRules': {
                'AutomaticallyAfterDays': 30, 'Duration': '2h', 'ScheduleExpression': 'rate(30 days)'}, **DATES})
    assert found == {'db': {
        'id': get_non_provider_id(arn('db')), 'arn': arn('db'), 'name': 'db', 'description': 'd', 'created_date': days_ago(5),
        'last_changed_date': days_ago(1), 'last_accessed_date': days_ago(2), 'last_rotated_date': days_ago(3),
        'next_rotation_date': days_ago(4), 'deleted_date': None, 'owning_service': 'rds', 'primary_region': REGION,
        'replication_status': replicas, 'tags': tags, 'secret_versions_to_stages': stages, 'kms': 'alias/mine',
        'kms_key_type': 'customer_managed', 'details_status': 'complete', 'rotation_enabled': True, 'rotation': True,
        'rotation_lambda_arn': 'arn:lambda', 'rotation_interval': 30, 'rotation_schedule': 'rate(30 days)', 'rotation_window': '2h',
        'rotation_status': 'enabled', 'unused_status': 'in_use', 'days_since_last_access': 2, 'unused_threshold_days': 90,
        'policy': PARTNER, 'policy_status': 'present', 'policy_exposure': 'cross_account',
        'policy_external_principals': [OTHER_ACCOUNT]}}
    assert gaps == [] and account.messages == 0


def test_a_secret_with_the_necessary_fields_only():
    found, gaps, _ = collect_secrets('db')
    shown = {name: value for name, value in found['db'].items() if value is not None}
    assert shown == {
        'id': get_non_provider_id(arn('db')), 'arn': arn('db'), 'name': 'db', 'created_date': days_ago(5), 'kms_key_type': 'aws_managed',
        'details_status': 'complete', 'rotation': False, 'rotation_status': 'disabled', 'unused_status': 'recently_created',
        'unused_threshold_days': 90, 'policy': {}, 'policy_status': 'none', 'policy_exposure': 'none', 'policy_external_principals': []}
    assert len(found['db']) == 32 and gaps == []


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('SecretList', ('NextToken', 'NextToken'), [entry('one')], [entry('two')])
    found, gaps, _ = collect_secrets(ListSecrets=pages)
    assert list(found) == ['one', 'two'] and gaps == []
    found, gaps, _ = collect_secrets(ListSecrets=broken_later(pages, 'NextToken', error('Throttling')))
    assert list(found) == ['one'] and gaps == [('partial', 'secretsmanager', 'ListSecretsError', None)]


def test_a_refused_detail_costs_only_itself():
    for operation, status in (('DescribeSecret', 'details_status'), ('GetResourcePolicy', 'policy_status')):
        found, gaps, account = collect_secrets('one', 'two', **{operation: denied()})
        assert [item[status] for item in found.values()] == ['unknown', 'unknown'] and account.messages == 2
        assert set(gaps) == {('denied', 'secretsmanager', operation + 'AccessDenied', None)}


def test_a_refused_list_is_a_gap():
    found, gaps, account = collect_secrets(ListSecrets=denied())
    assert found == {} and gaps == [('denied', 'secretsmanager', 'ListSecretsAccessDenied', None)] and account.messages == 1
