"""The credential report of IAM: how it is asked for, and what becomes of its rows."""
import hashlib

import pytest

from tests.contract.accounts.iam_api import arn
from tests.contract.aws_account import ACCOUNT, NOW
from tests.contract.aws_errors import denied, error
from tests.contract.iam_collection import collect

ROOT = '<root_account>'
KEY = arn('u2f', 'user/anna/key-ABCDEF')  # A passkey or a security key.
OLD, NEW = '2026-01-02T03:04:05+00:00', '2026-03-02T03:04:05+00:00'


def row(name, values, **answers):
    service, gaps, account = collect(report={name: values}, answers=answers)
    return next(iter(service['credential_reports'].values())), gaps, account


def test_a_row_keeps_its_columns_and_gets_an_identity():
    found, gaps, account = row('anna', {'password_enabled': 'true', 'cert_1_active': 'true'})
    assert gaps == [] and found['id'] == 'scoutid-' + hashlib.sha1(b'anna').hexdigest() and found['partition'] == 'aws'
    assert found['name'] == found['user'] == 'anna' and found['arn'] == arn('user', 'anna')
    assert (found['password_enabled'], found['cert_1_active'], found['cert_2_active']) == ('true', 'true', 'false')
    assert found['access_key_1_last_used_region'] == 'N/A'  # Only dates are turned into None.
    assert account.requests['iam:GenerateCredentialReport'] == account.requests['iam:GetCredentialReport'] == 1


@pytest.mark.parametrize('text', ['N/A', 'no_information'])
def test_a_date_that_is_not_there_is_none(text):
    names = ['password_last_used', 'password_last_changed', *(
        f'access_key_{number}_{end}' for number in (1, 2) for end in ('last_used_date', 'last_rotated'))]
    found, _, _ = row('anna', dict.fromkeys(names, text))
    assert {found[name] for name in names} == {None} and found['last_used'] is None


@pytest.mark.parametrize('newest', ['password_last_used', 'access_key_1_last_used_date', 'access_key_2_last_used_date'])
def test_the_last_use_is_the_newest_of_three(newest):
    dates = {'password_last_used': OLD, 'access_key_1_last_used_date': OLD, 'access_key_2_last_used_date': 'N/A', newest: NEW}
    assert row('anna', dates)[0]['last_used'] == NEW


def devices(*serials):
    return {'MFADevices': [{'UserName': 'anna', 'SerialNumber': serial, 'EnableDate': NOW} for serial in serials],
            'IsTruncated': False}


@pytest.mark.parametrize('active, answer, expected', [
    ('false', None, False), ('true', devices('GAHT12345678'), True), ('true', devices(arn('mfa', 'anna')), False),
    ('true', devices('GAHT12345678', arn('mfa', 'anna')), False), ('true', devices(), False), ('true', denied(), None),
    ('true', devices(KEY), True), ('true', devices(KEY, 'GAHT12345678'), True), ('true', devices(KEY, arn('mfa', 'anna')), False),
    ('true', devices(KEY.replace('arn:aws:', 'arn:aws-us-gov:')), True), ('true', devices(arn('later-kind', 'x')), None),
    ('true', devices(arn('later-kind', 'x'), arn('mfa', 'anna')), False)],
    ids=['no MFA', 'token', 'virtual', 'token and virtual', 'no device', 'refused', 'FIDO', 'FIDO and token', 'FIDO and virtual',
         'FIDO in GovCloud', 'a new kind', 'a new kind and virtual'])
def test_hardware_mfa_of_a_user(active, answer, expected):
    found, _, account = row('anna', {'mfa_active': active}, ListMFADevices=answer)
    assert found['mfa_active_hardware'] is expected
    assert account.requests['iam:ListMFADevices'] == (active == 'true')


def test_the_report_names_the_types_of_the_devices():
    def types(*serials):
        return row('anna', {'mfa_active': 'true'}, ListMFADevices=devices(*serials))[0].get('mfa_device_types')
    assert types(KEY, 'GAHT12345678', arn('mfa', 'anna'), arn('mfa', 'other')) == [
        'hardware_totp_token', 'passkey_or_security_key', 'virtual']
    assert types(arn('later-kind', 'x')) == ['unknown'] and types() is None


def virtual(name, enabled=True):
    return {'SerialNumber': arn('mfa', 'x'), 'User': {
        'Path': '/', 'UserName': 'x', 'UserId': 'U' * 16, 'Arn': f'arn:aws:iam::{ACCOUNT}:{name}', 'CreateDate': NOW},
        **({'EnableDate': NOW} if enabled else {})}


@pytest.mark.parametrize('answer, expected', [
    ({'VirtualMFADevices': [virtual('root')], 'IsTruncated': False}, False),
    ({'VirtualMFADevices': [virtual('root', enabled=False)], 'IsTruncated': False}, True),
    ({'VirtualMFADevices': [virtual('user/x')], 'IsTruncated': False}, True),
    ({'VirtualMFADevices': [], 'IsTruncated': False}, True), (denied(), None), (error('ThrottlingException'), None)],
    ids=['virtual', 'switched off', 'of a user', 'none', 'refused', 'throttled'])
def test_hardware_mfa_of_the_root_is_what_no_virtual_device_explains(answer, expected):
    found, _, account = row(ROOT, {'mfa_active': 'true'}, ListVirtualMFADevices=answer)
    assert found['mfa_active_hardware'] is expected
    assert account.requests['iam:ListVirtualMFADevices'] == 1 and account.requests['iam:ListMFADevices'] == 0


def test_a_report_that_is_being_made_is_waited_for():
    states = iter(['STARTED', 'INPROGRESS', 'COMPLETE'])
    found, gaps, account = row('anna', {}, GenerateCredentialReport=lambda request: {'State': next(states)})
    assert found['name'] == 'anna' and gaps == [] and account.requests['iam:GenerateCredentialReport'] == 3


@pytest.mark.parametrize('answers, requests, statuses', [
    ({'GenerateCredentialReport': {'State': 'STARTED'}}, (3, 0), []),
    ({'GenerateCredentialReport': denied()}, (1, 0), ['denied']), ({'GetCredentialReport': denied()}, (1, 1), ['denied']),
    ({'GetCredentialReport': error('ReportNotPresent', 410)}, (1, 1), ['failed'])],
    ids=['never ready', 'not allowed to make', 'not allowed to read', 'gone'])
def test_a_missing_report_leaves_no_rows(answers, requests, statuses):
    service, gaps, account = collect(answers=answers)
    assert service['credential_reports'] == {}
    assert (account.requests['iam:GenerateCredentialReport'], account.requests['iam:GetCredentialReport']) == requests
    assert [gap[0] for gap in gaps] == statuses
    assert account.messages
