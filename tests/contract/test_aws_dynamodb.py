"""DynamoDB tables as their collector delivers them, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

BACKUP = {'BackupName': 'daily', 'BackupArn': 'arn:aws:dynamodb:eu-west-1:111111111111:table/one/backup/1'}
TAG = {'Key': 'team', 'Value': 'data'}


def arn(name):
    return f'arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/{name}'


def table(name, **change):
    return {'TableName': name, 'TableId': 'id-' + name, 'TableArn': arn(name), 'TableStatus': 'ACTIVE', 'CreationDateTime': NOW,
            'AttributeDefinitions': [{'AttributeName': 'k', 'AttributeType': 'S'}], 'ItemCount': 3, 'TableSizeBytes': 9,
            'KeySchema': [{'AttributeName': 'k', 'KeyType': 'HASH'}],
            'ProvisionedThroughput': {'ReadCapacityUnits': 0, 'WriteCapacityUnits': 0}, **change}


def recovery(status='ENABLED', **change):
    return {'ContinuousBackupsDescription': {
        'ContinuousBackupsStatus': 'ENABLED', 'PointInTimeRecoveryDescription': {'PointInTimeRecoveryStatus': status}, **change}}


def pages(place, token, *contents):
    """An operation with pages. Its tokens are names and ARNs, which the SDK does not accept if they are short."""
    answer, padding = paged(place, token, *contents), 'x' * 40

    def respelled(request):
        reply = answer({name: str(value).removeprefix(padding) for name, value in request.items()})
        return {name: padding + value if name == token[1] else value for name, value in reply.items()}
    return respelled


def collect_tables(*names, **answers):
    """(tables, gaps, account)"""
    every = {'ListTables': {'TableNames': list(names)}, 'DescribeTable': lambda request: {'Table': table(request['TableName'])},
             'ListBackups': {'BackupSummaries': [BACKUP]}, 'DescribeContinuousBackups': recovery(),
             'ListTagsOfResource': {'Tags': [TAG]}, **answers}
    service, gaps, account = collect('dynamodb', {'dynamodb:' + name: answer for name, answer in every.items()})
    return service['regions'][REGION]['tables'], gaps, account


def test_a_table():
    found, gaps, account = collect_tables('one')
    assert gaps == [] and account.messages == 0
    raw = table('one')
    assert found == {'id-one': {
        'name': 'one', 'id': 'id-one', 'arn': arn('one'), 'attribute_definitions': raw['AttributeDefinitions'],
        'key_schema': raw['KeySchema'], 'table_status': 'ACTIVE', 'creation_date_time': NOW,
        'provisioned_throughput': raw['ProvisionedThroughput'], 'table_size_bytes': 9, 'item_count': 3,
        'backup_summaries': [BACKUP], 'continuous_backups': recovery()['ContinuousBackupsDescription'], 'tags': [TAG],
        'automatic_backups_enabled': True, 'sse_enabled': False}}


def test_encryption_with_a_key_of_kms_and_no_recovery():
    found, _, _ = collect_tables('one', DescribeContinuousBackups=recovery('DISABLED'), DescribeTable={
        'Table': table('one', SSEDescription={'Status': 'ENABLED'})})
    assert found['id-one']['sse_enabled'] is True and found['id-one']['automatic_backups_enabled'] is False


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    tables = pages('TableNames', ('ExclusiveStartTableName', 'LastEvaluatedTableName'), ['one'], ['two'])
    found, gaps, _ = collect_tables(
        ListTables=tables, ListTagsOfResource=pages('Tags', ('NextToken', 'NextToken'), [TAG], [TAG]),
        ListBackups=pages('BackupSummaries', ('ExclusiveStartBackupArn', 'LastEvaluatedBackupArn'), [BACKUP], [BACKUP]))
    assert gaps == [] and list(found) == ['id-one', 'id-two']
    assert found['id-one']['tags'] == [TAG, TAG] and found['id-one']['backup_summaries'] == [BACKUP, BACKUP]
    found, gaps, _ = collect_tables(ListTables=broken_later(tables, 'ExclusiveStartTableName', error('Throttling')))
    assert list(found) == ['id-one'] and gaps == [('failed', 'dynamodb', 'ListTablesThrottling', REGION)]


def test_a_refused_list_is_a_gap():
    found, gaps, account = collect_tables(ListTables=denied())
    assert found == {} and gaps == [('denied', 'dynamodb', 'AccessDenied', REGION)] and account.messages == 1


@pytest.mark.parametrize('operation, fields', [
    ('ListBackups', ['backup_summaries']), ('ListTagsOfResource', ['tags']),
    ('DescribeContinuousBackups', ['continuous_backups', 'automatic_backups_enabled'])])
def test_one_refused_detail_is_unknown_and_keeps_the_table(operation, fields):
    whole, _, _ = collect_tables('one')
    found, _, account = collect_tables('one', **{operation: denied()})
    assert found['id-one'] == {**whole['id-one'], **dict.fromkeys(fields)} and account.messages == 1


def test_a_table_that_was_deleted_meanwhile_is_no_failure():
    _, gaps, account = collect_tables('one', ListBackups=error('ResourceNotFoundException'))
    assert gaps == [] and account.messages == 0
