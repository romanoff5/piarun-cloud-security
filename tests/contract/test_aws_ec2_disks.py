"""Images, volumes, snapshots and settings of EC2 as the collector delivers them, from answers described by hand."""
import pytest

from tests.contract.accounts.ec2_api import image, sharing, snapshot, volume
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

THROTTLED = error('Throttling')
TOKEN = ('NextToken', 'NextToken')
LISTS = {'images': ('DescribeImages', 'Images', [image(f'ami-{name}', public=False) for name in 'ab']),
         'volumes': ('DescribeVolumes', 'Volumes', [volume(f'vol-{name}', encrypted=True) for name in 'ab']),
         'snapshots': ('DescribeSnapshots', 'Snapshots', [snapshot(f'snap-{name}', encrypted=True) for name in 'ab'])}


def collect_region(**answers):
    """(what EC2 has in the Region, gaps, account)"""
    named = {name if ':' in name else 'ec2:' + name: answer for name, answer in answers.items()}
    service, gaps, account = collect('ec2', named)
    return service['regions'][REGION], gaps, account


def arn(kind, name):
    return f'arn:aws:ec2:{REGION}:{ACCOUNT}:{kind}/{name}'


def test_an_image():
    asked = []

    def images(request):
        asked.append(request)
        return {'Images': [image('ami-1', public=True)]}
    region, gaps, account = collect_region(DescribeImages=images)
    assert gaps == [] and account.messages == 0
    assert region['images'] == {'ami-1': {**image('ami-1', public=True), 'id': 'ami-1', 'name': 'ami-1',
                                          'arn': arn('amazon-machine-image', 'ami-1')}}
    assert asked == [{'Filters': [{'Name': 'owner-id', 'Values': [ACCOUNT]}]}]


@pytest.mark.parametrize('problem, manager, messages', [
    (None, 'CUSTOMER', 0), (denied(), None, 1), (error('NotFoundException'), None, 0)])
def test_a_volume_and_who_manages_its_key(problem, manager, messages):
    """A key that is gone is only a warning."""
    raw = {**volume('vol-1', encrypted=True), 'KmsKeyId': 'key-1', 'Tags': [{'Key': 'Name', 'Value': 'data'}]}
    region, gaps, account = collect_region(
        DescribeVolumes={'Volumes': [raw, volume('vol-2', encrypted=False)]},
        **{'kms:DescribeKey': problem or {'KeyMetadata': {'KeyId': 'key-1', 'KeyManager': 'CUSTOMER'}}})
    expected = {**raw, 'id': 'vol-1', 'name': 'data', 'KeyManager': manager, 'arn': arn('volume', 'vol-1')}
    del expected['VolumeId']
    assert region['volumes']['vol-1'] == expected and gaps == [] and account.messages == messages
    assert (region['volumes']['vol-2']['name'], region['volumes']['vol-2']['KeyManager']) == ('vol-2', None)
    assert account.requests['kms:DescribeKey'] == 1


def test_a_snapshot():
    region, gaps, account = collect_region(
        DescribeSnapshots={'Snapshots': [{**snapshot('snap-1', encrypted=True), 'KmsKeyId': 'key-1'},
                                         snapshot('snap-2', False)]},
        DescribeSnapshotAttribute=sharing(['snap-1']))
    first, second = region['snapshots'].values()
    raw = snapshot('snap-1', encrypted=True)
    assert gaps == [] and first == {
        'id': 'snap-1', 'name': 'snap-1', 'description': 'synthetic', 'public': True, 'encrypted': True, 'kms_key_id': 'key-1',
        'owner_id': ACCOUNT, 'progress': '100%', 'start_time': raw['StartTime'], 'state': 'completed', 'volume_id': 'vol-own',
        'volume_size': 8, 'create_volume_permissions': [{'Group': 'all'}], 'arn': arn('snapshot', 'snap-1')}
    assert (second['public'], second['create_volume_permissions'], second['kms_key_id']) == (False, [], None)
    assert account.requests['ec2:DescribeSnapshotAttribute'] == 2


@pytest.mark.parametrize('problem, status, messages', [
    (denied(), 'denied', 1), (THROTTLED, 'failed', 1), (error('InvalidSnapshot.NotFound'), 'failed', 0)])
def test_a_snapshot_whose_sharing_is_unknown(problem, status, messages):
    region, gaps, account = collect_region(
        DescribeSnapshots={'Snapshots': [snapshot('snap-1', True)]}, DescribeSnapshotAttribute=problem)
    found = region['snapshots']['snap-1']
    assert found['public'] is None and found['create_volume_permissions'] is None
    code = problem.response['Error']['Code']
    assert gaps == [(status, 'ec2', 'DescribeSnapshotAttribute' + code, REGION)] and account.messages == messages


@pytest.mark.parametrize('name', LISTS)
def test_every_page_is_read(name):
    operation, key, (first, second) = LISTS[name]
    region, gaps, _ = collect_region(**{operation: paged(key, TOKEN, [first], [second])})
    assert gaps == [] and [found[-1] for found in region[name]] == ['a', 'b']


@pytest.mark.parametrize('name', LISTS)
def test_a_later_page_that_fails(name):
    """The pages before it stay. Lists that EC2 needs whole name their operation also in the gap of a refusal."""
    operation, key, (first, second) = LISTS[name]
    pages = paged(key, TOKEN, [first], [second])
    region, gaps, account = collect_region(**{operation: broken_later(pages, 'NextToken', denied())})
    if name == 'images':
        assert gaps == [('denied', 'ec2', operation + 'AccessDenied', REGION)]
    else:
        assert gaps == [('denied', 'ec2', 'AccessDenied', REGION)]
    assert len(region[name]) == 1 and account.messages == 1
    region, gaps, account = collect_region(**{operation: broken_later(pages, 'NextToken', THROTTLED)})
    assert len(region[name]) == 1 and gaps == [('failed', 'ec2', operation + 'Throttling', REGION)] and account.messages == 1


def test_settings_of_a_region():
    region, gaps, _ = collect_region(
        GetEbsEncryptionByDefault={'EbsEncryptionByDefault': True}, GetEbsDefaultKmsKeyId={'KmsKeyId': 'alias/own'},
        GetInstanceMetadataDefaults={'AccountLevel': {'HttpTokens': 'optional', 'HttpTokensEnforced': 'disabled'}})
    assert gaps == [] and region['regional_settings'] == {0: {
        'ebs_encryption_default': True, 'ebs_default_encryption_key_id': 'alias/own',
        'account_imds_defaults': {'HttpTokens': 'optional', 'HttpTokensEnforced': 'disabled'},
        'account_imds_default_status': 'not_required'}}


@pytest.mark.parametrize('problem, status', [(denied(), 'denied'), (THROTTLED, 'failed')])
@pytest.mark.parametrize('operation, lost', [
    ('GetEbsEncryptionByDefault', 'ebs_encryption_default'), ('GetEbsDefaultKmsKeyId', 'ebs_default_encryption_key_id')])
def test_a_setting_that_cannot_be_read_costs_only_itself(operation, lost, problem, status):
    """X-55: unknown, so no rule may pass because of it."""
    region, gaps, account = collect_region(**{operation: problem})
    whole, _, _ = collect_region()
    assert region['regional_settings'] == {0: {**whole['regional_settings'][0], lost: None}} and account.messages == 1
    assert gaps == [(status, 'ec2', operation + problem.response['Error']['Code'], REGION)]


def test_refused_metadata_defaults_are_unknown():
    region, gaps, account = collect_region(GetInstanceMetadataDefaults=denied())
    settings = region['regional_settings'][0]
    assert (settings['account_imds_defaults'], settings['account_imds_default_status']) == ({}, 'unknown')
    assert settings['ebs_encryption_default'] is False and account.messages == 1
    assert gaps == [('denied', 'ec2', 'GetInstanceMetadataDefaultsAccessDenied', None)]
