"""Answers of the IAM API for users, groups, roles and policies that are described by plain data."""
import csv
import io
import json

from tests.contract.aws_account import ACCOUNT, NOW, days_ago
from tests.contract.aws_errors import error


REPORT_COLUMNS = (
    'user arn user_creation_time password_enabled password_last_used password_last_changed password_next_rotation mfa_active '
    'access_key_1_active access_key_1_last_rotated access_key_1_last_used_date access_key_1_last_used_region '
    'access_key_1_last_used_service access_key_2_active access_key_2_last_rotated access_key_2_last_used_date '
    'access_key_2_last_used_region access_key_2_last_used_service cert_1_active cert_1_last_rotated cert_2_active '
    'cert_2_last_rotated').split()
SUPPORT_POLICY = 'arn:aws:iam::aws:policy/AWSSupportAccess'


def arn(kind, name):
    return f'arn:aws:iam::{ACCOUNT}:{kind}/{name}'


def unique_id(prefix, name):
    return f'{prefix}SYNTHETIC0000{name.upper()}'


def document(*statements):
    """A policy document. A statement is complete, or names only what differs from "allow reading one bucket"."""
    usual = {'Effect': 'Allow', 'Action': 's3:GetObject', 'Resource': 'arn:aws:s3:::reports/*'}
    parts = [statement if 'Effect' in statement else {**usual, **statement} for statement in statements]
    for part in parts:
        if 'NotAction' in part:
            part.pop('Action', None)
    return json.dumps({'Version': '2012-10-17', 'Statement': parts})


def one_statement(statement):
    """As document, but the statement is an object and not a list. AWS accepts and returns both."""
    policy = json.loads(document(statement))
    return json.dumps({**policy, 'Statement': policy['Statement'][0]})


def trust(principal, **more):
    return document({'Effect': 'Allow', 'Principal': principal, 'Action': 'sts:AssumeRole', **more})


def _dates_of(values):
    """AWS names a day for every password and active key: when it was set, or made or changed."""
    made = {'password_enabled': 'password_last_changed', **{
        f'access_key_{number}_active': f'access_key_{number}_last_rotated' for number in (1, 2)}}
    return {date: days_ago(10).isoformat() for status, date in made.items() if values.get(status) == 'true'}


def credential_report(rows):
    """The CSV file of the credential report. A row names what differs from an account without credentials."""
    output = io.StringIO()
    writer = csv.DictWriter(output, REPORT_COLUMNS, restval='N/A', lineterminator='\n')
    writer.writeheader()
    for name, values in rows.items():
        kind = f'arn:aws:iam::{ACCOUNT}:root' if name == '<root_account>' else arn('user', name)
        inactive = {column: 'false' for column in REPORT_COLUMNS if column.endswith('_active')}
        writer.writerow({'user': name, 'arn': kind, 'user_creation_time': days_ago(400).isoformat(),
                         'password_enabled': 'false', **inactive, **_dates_of(values), **values})
    return {'Content': output.getvalue().encode(), 'ReportFormat': 'text/csv', 'GeneratedTime': NOW}


def _entity(kind, name, **more):
    return {f'{kind}Name': name, f'{kind}Id': unique_id(kind[0], name), 'Arn': arn(kind.lower(), name), 'Path': '/',
            'CreateDate': days_ago(400), **more}


def _user_answers(users):
    def login(request):
        if not users[request['UserName']].get('password'):
            raise error('NoSuchEntity', 404)
        return {'LoginProfile': {'UserName': request['UserName'], 'CreateDate': days_ago(400)}}

    def keys(request):
        name = request['UserName']
        return {'AccessKeyMetadata': [
            {'UserName': name, 'AccessKeyId': unique_id('AKIA', f'{name}{number}'), 'Status': status,
             'CreateDate': days_ago(age)}
            for number, (status, age) in enumerate(users[name].get('keys', []))]}

    def devices(request):
        name = request['UserName']
        serial = arn('mfa', name)
        return {'MFADevices': [{'UserName': name, 'SerialNumber': serial, 'EnableDate': days_ago(300)}]
                if users[name].get('mfa') else []}

    return {'iam:ListUsers': {'Users': [_entity('User', name) for name in users]},
            'iam:GetUser': lambda request: {'User': _entity('User', request['UserName'])},
            'iam:GetLoginProfile': login, 'iam:ListAccessKeys': keys, 'iam:ListMFADevices': devices,
            'iam:ListGroupsForUser': lambda request: {'Groups': [_entity('Group', name) for name in
                                                                 users[request['UserName']].get('groups', [])]}}


def _inline_answers(kind, entities):
    def names(request):
        return {'PolicyNames': list(entities[request[f'{kind}Name']].get('inline', {}))}

    def policy(request):
        name = request[f'{kind}Name']
        return {f'{kind}Name': name, 'PolicyName': request['PolicyName'],
                'PolicyDocument': entities[name]['inline'][request['PolicyName']]}

    return {f'iam:List{kind}Policies': names, f'iam:Get{kind}Policy': policy}


def _role(name, role):
    return _entity('Role', name, AssumeRolePolicyDocument=role['trust'])


def _role_answers(roles):
    def profiles(request):
        name = request['RoleName']
        profile = {'Path': '/', 'InstanceProfileName': name, 'InstanceProfileId': unique_id('AIPA', name),
                   'CreateDate': days_ago(400), 'Arn': arn('instance-profile', name), 'Roles': [_role(name, roles[name])]}
        return {'InstanceProfiles': [profile] if roles[name].get('profile') else []}

    return {'iam:ListRoles': {'Roles': [_role(name, role) for name, role in roles.items()]},
            'iam:GetRole': lambda request: {'Role': _role(request['RoleName'], roles[request['RoleName']])},
            'iam:ListInstanceProfilesForRole': profiles}


def _policy_answers(policies, support_role):
    by_arn = {arn('policy', name): (name, policy) for name, policy in policies.items()}
    by_arn[SUPPORT_POLICY] = ('AWSSupportAccess', {'attached': support_role, 'document': document({'Action': 'support:*'})})

    def listing(request):
        return {'Policies': [{
            'PolicyName': name, 'PolicyId': unique_id('ANPA', name), 'Arn': key, 'Path': '/', 'DefaultVersionId': 'v1',
            'AttachmentCount': int(policy.get('attached', True)), 'PermissionsBoundaryUsageCount': 0, 'IsAttachable': True}
            for key, (name, policy) in by_arn.items()
            if (policy.get('attached', True) or not request.get('OnlyAttached'))
            and request.get('Scope', 'All') in ('All', 'AWS' if key == SUPPORT_POLICY else 'Local')]}

    def entities(request):
        attached = by_arn[request['PolicyArn']][1].get('attached', True)
        return {'PolicyGroups': [], 'PolicyUsers': [],
                'PolicyRoles': [{'RoleName': 'support', 'RoleId': unique_id('R', 'support')}] if attached else []}

    return {'iam:ListPolicies': listing, 'iam:ListEntitiesForPolicy': entities,
            'iam:GetPolicyVersion': lambda request: {'PolicyVersion': {
                'VersionId': 'v1', 'IsDefaultVersion': True, 'Document': by_arn[request['PolicyArn']][1]['document']}}}


def iam_answers(users, groups, roles, policies, support_role):
    members = {name: [user for user, data in users.items() if name in data.get('groups', [])] for name in groups}
    return {
        **_user_answers(users), **_role_answers(roles), **_policy_answers(policies, support_role),
        **_inline_answers('User', users), **_inline_answers('Group', groups), **_inline_answers('Role', roles),
        'iam:ListGroups': {'Groups': [_entity('Group', name) for name in groups]},
        'iam:GetGroup': lambda request: {'Group': _entity('Group', request['GroupName']), 'Users': [
            _entity('User', user) for user in members[request['GroupName']]]}}
