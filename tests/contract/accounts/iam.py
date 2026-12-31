"""IAM and KMS: one careful account, and the same account with one resource for each mistake."""
from tests.contract.accounts.iam_api import arn, credential_report, document, iam_answers, one_statement, trust, unique_id
from tests.contract.aws_account import ACCOUNT, OTHER_ACCOUNT, days_ago


SERVICES = ('iam', 'ec2', 'kms')
OPTIONS = {'regions': []}  # A role is unused only if no Region has an instance with it.
EC2 = trust({'Service': 'ec2.amazonaws.com'})
PARTNER = {'AWS': f'arn:aws:iam::{OTHER_ACCOUNT}:root'}
NARROW = {'Resource': arn('role', 'batch')}
ANY_ROLE = {'Action': 'sts:AssumeRole', 'Resource': '*'}
PASS_ANY_ROLE = {'Action': 'iam:PassRole', 'Resource': '*'}
PASS_ROLES_BY_PATTERN = {'Action': 'iam:PassRole', 'Resource': arn('role', '*')}  # A text, not a list.
ALL_BUT_IAM = {'NotAction': 'iam:*', 'Resource': '*'}
EVERYTHING = {'Action': '*', 'Resource': '*'}

GOOD_USERS = {
    'anna': {'password': True, 'mfa': True, 'groups': ['staff']},
    'robot': {'keys': [('Active', 10)], 'groups': ['staff']},
    'rotated': {'keys': [('Active', 10), ('Inactive', 20)], 'groups': ['staff']},
}
BAD_USERS = {
    'nomfa': {'password': True, 'groups': ['staff']},
    'oldkey': {'keys': [('Active', 91)], 'groups': ['staff']},
    'oldinactive': {'keys': [('Inactive', 91)], 'groups': ['staff']},
    'twokeys': {'keys': [('Active', 10), ('Active', 20)], 'groups': ['staff']},
    'both': {'password': True, 'mfa': True, 'keys': [('Active', 10)], 'groups': ['staff']},
    'userinline': {'groups': ['staff'], 'inline': {'read': document({})}},
    'usernot': {'groups': ['staff'], 'inline': {'p': document(ALL_BUT_IAM)}},
    'userassume': {'groups': ['staff'], 'inline': {'p': document(ANY_ROLE)}},
    'userpass': {'groups': ['staff'], 'inline': {'p': document(PASS_ANY_ROLE)}},
    'useradmin': {'groups': ['staff'], 'inline': {'p': document(EVERYTHING)}},
}
GOOD_GROUPS = {'staff': {}}
BAD_GROUPS = {
    'nobody': {},
    'groupinline': {'inline': {'read': document({})}},
    'groupnot': {'inline': {'p': document(ALL_BUT_IAM)}},
    'groupassume': {'inline': {'p': document(ANY_ROLE)}},
    'grouppass': {'inline': {'p': document(PASS_ANY_ROLE)}},
    'groupadmin': {'inline': {'p': one_statement(EVERYTHING)}},
}
GOOD_ROLES = {
    'server': {'trust': EC2, 'profile': True},
    'batch': {'trust': trust({'Service': 'lambda.amazonaws.com'})},
    'partnersafe': {'trust': trust(PARTNER, Condition={'StringEquals': {'sts:ExternalId': 'synthetic'}})},
    'partnermfa': {'trust': trust(PARTNER, Condition={'Bool': {'aws:MultiFactorAuthPresent': 'true'}})},
    'own': {'trust': trust({'AWS': f'arn:aws:iam::{ACCOUNT}:root'})},
}
BAD_ROLES = {
    'idle': {'trust': EC2, 'profile': True},
    'partner': {'trust': trust(PARTNER)},
    'anyone': {'trust': trust({'AWS': '*'})},
    'roleinline': {'trust': trust({'Service': 'lambda.amazonaws.com'}), 'inline': {'read': document({})}},
    'rolenot': {'trust': trust({'Service': 'lambda.amazonaws.com'}), 'inline': {'p': document(ALL_BUT_IAM)}},
    'roleassume': {'trust': trust({'Service': 'lambda.amazonaws.com'}), 'inline': {'p': document(ANY_ROLE)}},
    'rolepass': {'trust': trust({'Service': 'lambda.amazonaws.com'}), 'inline': {'p': document(PASS_ROLES_BY_PATTERN)}},
    'roleadmin': {'trust': trust({'Service': 'lambda.amazonaws.com'}), 'inline': {'p': document(EVERYTHING)}},
}
GOOD_POLICIES = {
    'reader': {'document': document({})},
    'assumer': {'document': document({'Action': 'sts:AssumeRole', **NARROW}, {'Action': 'iam:PassRole', **NARROW})},
    'guard': {'document': document({'Effect': 'Deny', 'Action': 'iam:DeleteUser', 'Resource': arn('user', '*')})},
}
BAD_POLICIES = {
    'admin': {'document': document(EVERYTHING)},
    'allbut': {'document': document(ALL_BUT_IAM)},
    'assumeany': {'document': document(ANY_ROLE)},
    'passany': {'document': document(PASS_ANY_ROLE)},
    'passpattern': {'document': document(PASS_ROLES_BY_PATTERN)},
    'passalone': {'document': one_statement(PASS_ROLES_BY_PATTERN)},
    'uselessdeny': {'document': document({'Effect': 'Deny', 'Action': 'iam:DeleteUser', 'Resource': arn('group', 'staff')})},
    'forgotten': {'document': document({}), 'attached': False},
}
GOOD_PASSWORDS = {'MinimumPasswordLength': 14, 'ExpirePasswords': True, 'MaxPasswordAge': 90, 'PasswordReusePrevention': 24}
BAD_PASSWORDS = {'MinimumPasswordLength': 8, 'ExpirePasswords': False}
FRESH, STALE = days_ago(5).isoformat(), days_ago(91).isoformat()
GOOD_REPORT = {
    '<root_account>': {'password_enabled': 'not_supported', 'password_last_used': days_ago(200).isoformat(),
                       'mfa_active': 'true'},
    'anna': {'password_enabled': 'true', 'password_last_used': FRESH, 'mfa_active': 'true'},
    'robot': {'access_key_1_active': 'true', 'access_key_1_last_used_date': FRESH},
}
BAD_REPORT = {
    '<root_account>': {'password_enabled': 'not_supported', 'password_last_used': FRESH, 'mfa_active': 'false',
                       'access_key_1_active': 'true', 'cert_1_active': 'true'},
    'nomfa': {'password_enabled': 'true', 'password_last_used': STALE},
    'oldkey': {'access_key_1_active': 'true', 'access_key_1_last_used_date': STALE},
    'both': {'access_key_2_active': 'true', 'access_key_2_last_used_date': STALE},
}
# rotation: the answer of GetKeyRotationStatus. AWS rotates only symmetric customer keys with its own key material.
GOOD_KEYS = {'rotating': {'rotation': True}, 'managed': {'KeyManager': 'AWS'}, 'imported': {'Origin': 'EXTERNAL'},
             'disabled': {'Enabled': False, 'KeyState': 'Disabled'}}
BAD_KEYS = {'fixed': {}}


def _instances(role):
    return {'Reservations': [{'ReservationId': 'r-1', 'OwnerId': ACCOUNT, 'Groups': [], 'Instances': [{
        'InstanceId': 'i-1', 'ImageId': 'ami-1', 'InstanceType': 't3.micro', 'LaunchTime': days_ago(5),
        'State': {'Name': 'running'}, 'Monitoring': {'State': 'disabled'}, 'VpcId': 'vpc-1', 'SubnetId': 'subnet-1',
        'SecurityGroups': [], 'NetworkInterfaces': [],
        'IamInstanceProfile': {'Arn': arn('instance-profile', role), 'Id': unique_id('AIPA', role)}}]}]}


def _key_answers(keys):
    def describe(request):
        name = request['KeyId']
        more = {key: value for key, value in keys[name].items() if key != 'rotation'}
        return {'KeyMetadata': {
            'KeyId': name, 'Arn': f'arn:aws:kms:eu-west-1:{ACCOUNT}:key/{name}', 'AWSAccountId': ACCOUNT, 'Enabled': True,
            'CreationDate': days_ago(400), 'KeyState': 'Enabled', 'Origin': 'AWS_KMS', 'KeyManager': 'CUSTOMER',
            'KeyUsage': 'ENCRYPT_DECRYPT', 'KeySpec': 'SYMMETRIC_DEFAULT', 'MultiRegion': False, **more}}

    owner_only = document({'Principal': {'AWS': f'arn:aws:iam::{ACCOUNT}:root'}, 'Action': 'kms:*', 'Resource': '*'})
    listing = [{'KeyId': name, 'KeyArn': f'arn:aws:kms:eu-west-1:{ACCOUNT}:key/{name}'} for name in keys]
    return {'kms:ListKeys': {'Keys': listing}, 'kms:DescribeKey': describe, 'kms:GetKeyPolicy': {'Policy': owner_only},
            'kms:GetKeyRotationStatus': lambda request: {'KeyRotationEnabled': bool(keys[request['KeyId']].get('rotation'))}}


def _settings(passwords, report):
    """The account itself, one VPC, and one instance that uses the role "server"."""
    vpc = {'VpcId': 'vpc-1', 'State': 'available', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False}
    return {'iam:GetAccountPasswordPolicy': {'PasswordPolicy': passwords},
            'iam:GetCredentialReport': credential_report(report),
            'ec2:DescribeVpcs': {'Vpcs': [vpc]}, 'ec2:DescribeInstances': _instances('server')}


def good():
    return {**iam_answers(GOOD_USERS, GOOD_GROUPS, GOOD_ROLES, GOOD_POLICIES, support_role=True), **_key_answers(GOOD_KEYS),
            **_settings(GOOD_PASSWORDS, GOOD_REPORT)}


def bad():
    entities = iam_answers({**GOOD_USERS, **BAD_USERS}, {**GOOD_GROUPS, **BAD_GROUPS}, {**GOOD_ROLES, **BAD_ROLES},
                           {**GOOD_POLICIES, **BAD_POLICIES}, support_role=False)
    return {**entities, **_key_answers({**GOOD_KEYS, **BAD_KEYS}),
            **_settings(BAD_PASSWORDS, {**GOOD_REPORT, **BAD_REPORT})}
