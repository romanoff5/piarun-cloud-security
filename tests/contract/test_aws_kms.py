"""KMS keys as the collector delivers them, from answers of AWS that a test describes by hand.

The recorded scan (tests/data/collection/kms.json) has no key whose rotation AWS is asked for. These tests have.
"""
import hashlib
import json
from types import SimpleNamespace

import boto3
import pytest

from piarun.providers.aws.facade.kms import KMSFacade
from piarun.providers.aws.resources.kms.base import KMS
from piarun.providers.run_context import get_current_run_context
from tests.contract.aws_account import ACCOUNT, NOW, REGION, SyntheticAccount
from tests.contract.aws_errors import denied, error
from tests.contract.aws_transport import connected
from tests.contract.test_aws_base import in_run

POLICY = {'Version': '2012-10-17', 'Statement': [{'Effect': 'Allow', 'Principal': '*', 'Action': 'kms:*', 'Resource': '*'}]}
SYMMETRIC = {'KeyId': 'k1', 'KeyState': 'Enabled', 'Origin': 'AWS_KMS', 'KeyManager': 'CUSTOMER',
             'KeyUsage': 'ENCRYPT_DECRYPT', 'KeySpec': 'SYMMETRIC_DEFAULT', 'CreationDate': NOW,
             'Description': ' for logs ', 'MultiRegion': False}


def arn(name):
    return f'arn:aws:kms:{REGION}:{ACCOUNT}:{name}'


def pages(key, *contents):
    """An operation with one page for each list."""
    def answer(request):
        number = int(request.get('Marker') or 0)
        more = {'NextMarker': str(number + 1)} if number + 1 < len(contents) else {}
        return {key: contents[number], 'Truncated': bool(more), **more}
    return answer


def listed(*names):
    return [{'KeyId': name, 'KeyArn': arn('key/' + name)} for name in names]


def collect(**answers):
    """({key: its resource}, gaps, account) for an account with one key, except for what the test says."""
    account = SyntheticAccount({'kms:' + name: answer for name, answer in {
        'ListKeys': {'Keys': listed('k1')}, 'DescribeKey': {'KeyMetadata': SYMMETRIC},
        'GetKeyPolicy': {'Policy': json.dumps(POLICY)}, 'GetKeyRotationStatus': {'KeyRotationEnabled': True},
        **answers}.items()})

    async def regions(*_, **__):
        return [REGION]

    async def action():
        session = boto3.Session('synthetic', 'synthetic', region_name=REGION)
        service = KMS(SimpleNamespace(kms=KMSFacade(session), partition='aws', build_region_list=regions))
        await service.fetch_all()
        account.messages = len(get_current_run_context().errors)  # A scan makes a gap from a message without one.
        return service

    with connected(account):
        service, gaps = in_run(action, 'kms')
    assert account.mistakes == []
    return service['regions'][REGION]['keys'], gaps, account


def test_a_key_has_every_fact_that_rules_and_the_report_use():
    keys, gaps, account = collect(
        GetKeyRotationStatus={'KeyRotationEnabled': True, 'RotationPeriodInDays': 180, 'NextRotationDate': NOW},
        ListAliases={'Aliases': [{'AliasName': 'alias/logs', 'AliasArn': arn('alias/logs'), 'TargetKeyId': 'k1'}]})
    assert gaps == []
    key = keys['k1']
    identifier = 'scoutid-' + hashlib.sha1(arn('alias/logs').encode()).hexdigest()
    assert key.pop('aliases') == [{
        'id': identifier, 'name': 'logs', 'arn': arn('alias/logs'), 'key_id': 'k1'}]
    assert key == {
        'id': 'k1', 'name': 'k1', 'arn': arn('key/k1'), 'policy': POLICY, 'policy_collection_status': 'complete',
        'rotation_enabled': True, 'rotation_status': 'enabled', 'rotation_period_days': 180, 'next_rotation_date': NOW,
        'creation_date': NOW, 'key_enabled': True, 'key_state': 'Enabled', 'description': 'for logs', 'origin': 'AWS_KMS',
        'key_manager': 'CUSTOMER', 'key_usage': 'ENCRYPT_DECRYPT', 'key_spec': 'SYMMETRIC_DEFAULT', 'multi_region': False,
        'multi_region_key_type': None, 'grants': {}, 'grants_count': 0, 'grants_collection_status': 'complete'}
    assert account.requests == {'kms:' + name: 1 for name in (
        'ListKeys', 'DescribeKey', 'GetKeyPolicy', 'ListAliases', 'GetKeyRotationStatus', 'ListGrants')}


@pytest.mark.parametrize('metadata, answer, expected', [
    ({}, {'KeyRotationEnabled': False}, (False, 'disabled')),
    ({}, denied(), (None, 'unavailable')),
    ({'KeyManager': 'AWS'}, None, (True, 'aws_managed')),
    ({'KeyManager': 'AWS', 'KeyUsage': 'SIGN_VERIFY', 'KeySpec': 'RSA_2048'}, None, (None, 'not_supported')),
    ({'KeyUsage': 'SIGN_VERIFY', 'KeySpec': 'RSA_2048'}, None, (None, 'not_supported')),
    ({'Origin': 'EXTERNAL'}, None, (None, 'not_supported')),
    ({'KeySpec': None}, None, (None, 'unknown'))],
    ids=['off', 'refused', 'managed by AWS', 'managed by AWS, asymmetric', 'asymmetric', 'imported', 'type unknown'])
def test_rotation(metadata, answer, expected):
    described = {name: value for name, value in {**SYMMETRIC, **metadata}.items() if value is not None}
    keys, _, account = collect(DescribeKey={'KeyMetadata': described}, GetKeyRotationStatus=answer)
    assert (keys['k1']['rotation_enabled'], keys['k1']['rotation_status']) == expected
    assert account.requests['kms:GetKeyRotationStatus'] == (answer is not None)  # Nobody asks where the answer is known.


def test_every_page_is_read():
    alias = [{'AliasName': f'alias/{name}', 'AliasArn': arn('alias/' + name), 'TargetKeyId': 'k1'} for name in 'ab']
    grants = [{'GrantId': name, 'KeyId': 'k1', 'IssuingAccount': f'arn:aws:iam::{ACCOUNT}:root', 'Operations': ['Decrypt']}
              for name in 'gh']
    keys, gaps, _ = collect(
        ListKeys=pages('Keys', listed('k1'), listed('k2')), ListAliases=pages('Aliases', alias[:1], alias[1:]),
        ListGrants=pages('Grants', grants[:1], grants[1:]))
    assert gaps == [] and list(keys) == ['k1', 'k2']
    assert [item['name'] for item in keys['k1']['aliases']] == ['a', 'b']
    assert {name: grant['arn'] for name, grant in keys['k1']['grants'].items()} == {
        name: arn('grant/' + name) for name in 'gh'}


def test_a_grant_keeps_what_aws_says():
    grant = {'GrantId': 'g', 'KeyId': 'k1', 'Name': 'reader', 'CreationDate': NOW, 'Operations': ['Decrypt'],
             'GranteePrincipal': 'arn:aws:iam::222222222222:role/r', 'RetiringPrincipal': 'arn:aws:iam::222222222222:role/s',
             'IssuingAccount': 'elsewhere', 'Constraints': {'EncryptionContextEquals': {'a': 'b'}}}
    keys, _, _ = collect(ListGrants={'Grants': [grant], 'Truncated': False})
    assert keys['k1']['grants'] == {'g': {
        'key_id': 'k1', 'grant_id': 'g', 'name': 'reader', 'create_date': NOW, 'grantee_principal': grant['GranteePrincipal'],
        'retiring_principal': grant['RetiringPrincipal'], 'issuing_account': 'elsewhere', 'operations': ['Decrypt'],
        'constraints': grant['Constraints'], 'arn': None}}  # Without the account there is no ARN, and none is guessed.


@pytest.mark.parametrize('problem, reason', [(denied(), 'denied'), (error('ThrottlingException'), 'partial')])
@pytest.mark.parametrize('operation, lost', [
    ('GetKeyPolicy', {'policy': None, 'policy_collection_status': 'failed'}),
    ('DescribeKey', {'key_state': None, 'key_enabled': None, 'key_manager': None, 'rotation_status': 'unknown'}),
    ('ListAliases', {'aliases': []}), ('ListGrants', {'grants': {}, 'grants_collection_status': 'partial'})])
def test_one_refused_detail_keeps_the_key(operation, lost, problem, reason):
    keys, gaps, account = collect(**{operation: problem})
    assert {name: keys['k1'][name] for name in lost} == lost
    assert keys['k1']['arn'] == arn('key/k1') and account.messages == 1
    assert operation != 'ListGrants' or [gap[:2] for gap in gaps] == [(reason, 'kms')]


def test_a_refused_list_of_keys_is_a_gap():
    keys, gaps, _ = collect(ListKeys=denied())
    assert keys == {} and [gap[:2] for gap in gaps] == [('denied', 'kms')]


@pytest.mark.parametrize('problem, left, status', [
    (denied(), ['k1'], 'denied'), (error('ThrottlingException'), [], 'failed')])
def test_a_failed_second_page_of_keys_is_a_gap(problem, left, status):
    def answer(request):
        if request.get('Marker'):
            raise problem
        return {'Keys': listed('k1'), 'Truncated': True, 'NextMarker': '1'}
    keys, gaps, _ = collect(ListKeys=answer)
    assert list(keys) == left and [gap[:2] for gap in gaps] == [(status, 'kms')]


@pytest.mark.parametrize('text, status', [('[]', 'partial'), ('{', 'failed')])
def test_a_policy_that_cannot_be_read_is_not_an_absent_policy(text, status):
    keys, _, _ = collect(GetKeyPolicy={'Policy': text})
    assert keys['k1']['policy'] is None and keys['k1']['policy_collection_status'] == status
