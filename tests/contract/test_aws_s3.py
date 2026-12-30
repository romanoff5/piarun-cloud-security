"""S3 buckets as their collector delivers them, from answers that a test describes by hand."""
from importlib import import_module
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import boto3
import pytest

from piarun.providers.run_context import get_current_run_context
from tests.contract.aws_account import ACCOUNT, NOW, REGION, SyntheticAccount
from tests.contract.aws_errors import denied, error
from tests.contract.aws_transport import connected
from tests.contract.network_collection import PACKAGE
from tests.contract.test_aws_base import in_run
from tests.contract.test_aws_elb import identifier

GROUP = 'http://acs.amazonaws.com/groups/'
BLOCK = {'BlockPublicAcls': True, 'IgnorePublicAcls': True, 'BlockPublicPolicy': True, 'RestrictPublicBuckets': True}
ABSENT = error('NoSuchBucket')


def listed(*names, date=NOW):
    return {'Buckets': [{'Name': name, 'CreationDate': date} for name in names]}


def grant(permission, **grantee):
    return {'Grantee': {'Type': 'Group' if 'URI' in grantee else 'CanonicalUser', **grantee}, 'Permission': permission}


def collect_s3(*names, regions=(REGION,), **answers):
    """(the service, gaps, account)"""
    account = SyntheticAccount({name if ':' in name else 's3:' + name: answer for name, answer in {
        'ListBuckets': listed(*names), 'GetBucketLocation': {'LocationConstraint': REGION},
        'GetPublicAccessBlock': {'PublicAccessBlockConfiguration': BLOCK}, **answers}.items()})

    async def action():
        session = boto3.Session('synthetic', 'synthetic', region_name=REGION)
        facade = SimpleNamespace(partition='aws', owner_id=ACCOUNT, session=session, s3_advanced=SimpleNamespace(
            collect=AsyncMock(return_value={'more': True})))
        facade.s3 = import_module(f'{PACKAGE}.facade.s3').S3Facade(session)
        service = import_module(f'{PACKAGE}.resources.s3.base').S3(facade)
        await service.fetch_all(regions=list(regions))
        account.messages = len(get_current_run_context().errors)
        return service

    with connected(account):
        found, gaps = in_run(action, 's3')
    assert account.mistakes == []
    return found, gaps, account


def only(service):
    bucket, = service['buckets'].values()
    return bucket


def test_a_bucket():
    service, gaps, account = collect_s3('data')
    assert gaps == [] and account.messages == 0
    assert service['bucket_inventory_status'] == 'complete' and service['advanced'] == {'more': True}
    assert service['buckets_count'] == 1 and list(service['buckets']) == [identifier('data')]
    known = {'name': 'data', 'id': identifier('data'), 'arn': 'arn:aws:s3:::data/*', 'region': REGION, 'CreationDate': str(NOW),
             'logging': 'Disabled', 'versioning_status_enabled': False, 'version_mfa_delete_enabled': False,
             'web_hosting_enabled': False, 'public_access_block_configuration': BLOCK,
             'acl_collection_status': 'success', 'policy_collection_status': 'absent', 'secure_transport_enabled': False}
    assert {name: only(service)[name] for name in known} == known and 'Name' not in only(service)


def test_settings_of_a_bucket():
    service, _, _ = collect_s3(
        'data', GetBucketLogging={'LoggingEnabled': {'TargetBucket': 'logs', 'TargetPrefix': 'data/'}},
        GetBucketVersioning={'Status': 'Enabled', 'MFADelete': 'Disabled'},
        GetBucketWebsite={'IndexDocument': {'Suffix': 'index.html'}})
    found = only(service)
    assert (found['logging'], found['web_hosting_enabled']) == ('logs/data/', True)
    assert (found['versioning_status_enabled'], found['version_mfa_delete_enabled']) == (True, False)
    redirect = {'RedirectAllRequestsTo': {'HostName': 'example.com'}}
    assert only(collect_s3('data', GetBucketWebsite=redirect)[0])['web_hosting_enabled'] is False


@pytest.mark.parametrize('place, region', [
    ('', 'us-east-1'), ('EU', 'eu-west-1'), ('eu-central-1', 'eu-central-1')])
def test_the_region_of_a_bucket(place, region):
    assert only(collect_s3('data', GetBucketLocation={'LocationConstraint': place})[0])['region'] == region


def test_who_the_access_control_list_lets_in():
    owner, service_group = grant('FULL_CONTROL', ID='abc', DisplayName='me'), GROUP + 's3/LogDelivery'
    service, _, _ = collect_s3('data', GetBucketAcl={'Grants': [
        owner, grant('READ', URI=GROUP + 'global/AllUsers'), grant('WRITE_ACP', URI=GROUP + 'global/AllUsers'),
        grant('READ_ACP', URI=GROUP + 'global/AuthenticatedUsers'), grant('WRITE', URI=service_group),
        grant('READ', ID='def'), grant('READ', EmailAddress='a@example.com')]})

    def allowed(*names):
        return {name: name in names for name in ('read', 'write', 'read_acp', 'write_acp')}
    assert only(service)['grantees'] == {
        'abc': {'DisplayName': 'me', 'permissions': allowed('read', 'write', 'read_acp', 'write_acp')},
        'AllUsers': {'DisplayName': 'Everyone', 'URI': GROUP + 'global/AllUsers', 'permissions': allowed('read', 'write_acp')},
        'AuthenticatedUsers': {'DisplayName': 'Authenticated users', 'URI': GROUP + 'global/AuthenticatedUsers',
                               'permissions': allowed('read_acp')},
        'LogDelivery': {'DisplayName': 'Log delivery', 'URI': service_group, 'permissions': allowed('write')},
        'def': {'DisplayName': 'def', 'permissions': allowed('read')},
        'Unknown': {'DisplayName': 'Unknown', 'permissions': allowed('read')}}


@pytest.mark.parametrize('operation, fields', [
    ('GetBucketLocation', {'region': None}), ('GetBucketLogging', {'logging': 'Unknown'}),
    ('GetBucketVersioning', {'versioning_status_enabled': None, 'version_mfa_delete_enabled': None}),
    ('GetBucketAcl', {'grantees': {}, 'acl_collection_status': 'failed'})])
def test_one_refused_setting_is_unknown_and_leaves_a_message(operation, fields):
    service, gaps, account = collect_s3('data', **{operation: denied()})
    assert {name: only(service)[name] for name in fields} == fields and account.messages == 1
    assert gaps == ([('partial', 's3', 'BucketACL', None)] if operation == 'GetBucketAcl' else [])
    service, _, account = collect_s3('data', **{operation: ABSENT})  # The bucket was deleted during the scan.
    assert {name: only(service)[name] for name in fields} == fields and account.messages == 0


def test_a_refused_website_is_unknown():
    service, _, account = collect_s3('data', GetBucketWebsite=denied())
    assert 'web_hosting_enabled' not in only(service) and account.messages == 1


def test_one_region_that_answers_is_enough():
    """A policy of the organization can refuse some Regions."""
    asked = []

    def buckets(_):
        asked.append(1)
        if len(asked) == 1:
            raise denied()
        return listed('data')
    service, gaps, _ = collect_s3(regions=['eu-north-1', REGION], ListBuckets=buckets)
    assert gaps == [] and only(service)['name'] == 'data' and service['bucket_inventory_status'] == 'complete'


def test_a_refused_list_is_no_empty_account():
    service, gaps, account = collect_s3(ListBuckets=denied())
    assert service['buckets'] == {} and service['bucket_inventory_status'] == 'incomplete'
    assert gaps == [('failed', 's3', 'ListBuckets', None)] and account.messages == 1
    service, gaps, account = collect_s3()
    assert service['buckets'] == {} and service['bucket_inventory_status'] == 'complete' and gaps == []


def test_a_throttled_page_of_buckets_costs_only_itself():
    """No Region returns the whole list, so the longest one counts (X-54)."""
    def pages(request):
        asked = request.get('ContinuationToken')
        if asked == 'end' or asked and len(regions) == 2:
            raise error('Throttling')
        regions.append(1) if not asked else None
        return {**listed(asked or 'one'), 'ContinuationToken': 'end' if asked else 'two'}
    regions = []
    service, gaps, _ = collect_s3(regions=['eu-north-1', REGION], ListBuckets=pages)
    assert [bucket['name'] for bucket in service['buckets'].values()] == ['one', 'two']
    assert all(bucket['region'] == REGION for bucket in service['buckets'].values())
    assert service['bucket_inventory_status'] == 'incomplete' and ('failed', 's3', 'ListBuckets', None) in gaps


def test_a_policy_that_refuses_requests_without_tls():
    """The policy, the lock and the other settings are read after the Region, and the verdict after the policy."""
    policy = {'Version': '2012-10-17', 'Statement': [{
        'Effect': 'Deny', 'Principal': '*', 'Action': 's3:*', 'Resource': ['arn:aws:s3:::data', 'arn:aws:s3:::data/*'],
        'Condition': {'Bool': {'aws:SecureTransport': 'false'}}}]}
    service, _, account = collect_s3(
        'data', GetBucketPolicy={'Policy': json.dumps(policy)}, GetBucketTagging={'TagSet': [
            {'Key': 'ObjectLockRequired', 'Value': 'true'}]}, GetObjectLockConfiguration={
                'ObjectLockConfiguration': {'ObjectLockEnabled': 'Enabled'}})
    found = only(service)
    assert found['secure_transport_enabled'] is True and found['tags'] == {'ObjectLockRequired': 'true'}
    assert (found['object_lock_status'], found['object_lock_default_retention_status']) == ('enabled', 'missing')
    assert account.requests['s3:GetObjectLockConfiguration'] == 1
