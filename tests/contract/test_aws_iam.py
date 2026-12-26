"""Users, groups, roles, policies and the password policy as the IAM collector delivers them."""
import pytest

from tests.contract.accounts.iam_api import arn, document, unique_id
from tests.contract.aws_account import days_ago
from tests.contract.aws_defaults import DEFAULTS
from tests.contract.aws_errors import denied, error
from tests.contract.iam_collection import LAMBDA, by_name, collect

READ = document({})
TAGS = {'Tags': [{'Key': 'team', 'Value': 'a'}], 'IsTruncated': False}


def test_a_user_has_every_fact_that_rules_and_the_report_use():
    service, gaps, account = collect(
        users={'anna': {'password': True, 'mfa': True, 'keys': [('Active', 10)], 'groups': ['staff'],
                        'inline': {'read': READ}}},
        groups={'staff': {}}, answers={'ListUserTags': TAGS})
    user = by_name(service['users'])['anna']
    assert gaps == [] and service['users_count'] == 1
    assert user['id'] == unique_id('U', 'anna') and user['arn'] == arn('user', 'anna') and user['CreateDate'] == days_ago(400)
    assert not {'UserId', 'UserName', 'Arn'} & {*user}
    assert user['groups'] == ['staff'] and user['Tags'] == user['tags']['Tags'] == [{'Key': 'team', 'Value': 'a'}]
    assert [key['Status'] for key in user['AccessKeys']] == ['Active']
    assert user['persistent_key_review_status'] == 'active'
    assert user['LoginProfile']['UserName'] == 'anna' and user['MFADevices'][0]['SerialNumber'] == arn('mfa', 'anna')
    assert [policy['name'] for policy in user['inline_policies'].values()] == ['read'] and user['inline_policies_count'] == 1
    # The policies of the customer and those of AWS are two lists (X-04).
    assert {name: number for name, number in account.requests.items() if number != 1} == {'iam:ListPolicies': 2}


def test_a_user_without_password_keys_and_tags():
    service, gaps, _ = collect(users={'robot': {}})
    user = by_name(service['users'])['robot']
    assert gaps == [] and 'LoginProfile' not in user and 'Tags' not in user
    assert user['login_profile_collection_status'] == 'complete' and user['persistent_key_review_status'] == 'none'
    assert user['AccessKeys'] == user['MFADevices'] == user['groups'] == [] and user['inline_policies'] == {}


@pytest.mark.parametrize('operation, expected, absent', [
    ('GetLoginProfile', {'login_profile_collection_status': 'failed'}, 'LoginProfile'),
    ('ListAccessKeys', {'persistent_key_review_status': 'unknown'}, 'AccessKeys'),
    ('ListMFADevices', {'MFADevices': None}, None),
    ('ListUserPolicies', {'inline_policy_collection_status': 'unknown', 'inline_policies': {}}, 'inline_policies_count')])
def test_a_refused_detail_of_a_user_is_unknown_and_not_empty(operation, expected, absent):
    service, gaps, _ = collect(users={'anna': {'password': True}}, answers={operation: denied()})
    user = by_name(service['users'])['anna']
    assert {name: user[name] for name in expected} == expected and absent not in user
    assert [gap[:2] for gap in gaps] == [('denied', 'iam')]


def test_a_group_has_its_users():
    service, gaps, _ = collect(
        users={'anna': {'groups': ['staff']}}, groups={'staff': {'inline': {'read': READ}}, 'empty': {}})
    groups = by_name(service['groups'])
    assert gaps == [] and service['groups_count'] == 2
    assert groups['staff']['id'] == unique_id('G', 'staff') and groups['staff']['arn'] == arn('group', 'staff')
    assert groups['staff']['users'] == [unique_id('U', 'anna')] and groups['empty']['users'] == []
    assert not {'GroupId', 'GroupName', 'Arn', 'Users'} & {*groups['staff']} and groups['staff']['Path'] == '/'


def test_the_users_of_a_group_are_unknown_if_aws_refuses_them():
    service, gaps, _ = collect(groups={'staff': {}}, answers={'GetGroup': denied()})
    assert by_name(service['groups'])['staff']['users'] is None and [gap[:2] for gap in gaps] == [('denied', 'iam')]


def test_a_role_has_every_fact_that_rules_and_the_report_use():
    service, gaps, _ = collect(roles={'job': {'trust': LAMBDA, 'profile': True, 'inline': {'read': READ}}},
                               answers={'ListRoleTags': TAGS})
    role = by_name(service['roles'])['job']
    assert gaps == [] and role['id'] == unique_id('R', 'job') and role['arn'] == arn('role', 'job')
    assert role['path'] == '/' and role['create_date'] == days_ago(400) and role['instances_count'] == 'N/A'
    assert role['description'] is None and role['max_session_duration'] is None
    assert role['instance_profiles'] == {unique_id('AIPA', 'job'): {'arn': arn('instance-profile', 'job'), 'name': 'job'}}
    assert role['instance_profiles_inventory_status'] == 'complete' and role['inline_policies_count'] == 1
    assert role['assume_role_policy']['PolicyDocument']['Statement'][0]['Action'] == 'sts:AssumeRole'
    assert role['Tags'] == [{'Key': 'team', 'Value': 'a'}] and 'tags' not in role and 'AssumeRolePolicyDocument' not in role


def test_a_refused_list_of_instance_profiles_is_no_empty_list():
    service, gaps, _ = collect(roles={'job': {'trust': LAMBDA}}, answers={'ListInstanceProfilesForRole': denied()})
    role = by_name(service['roles'])['job']
    assert role['instance_profiles'] == {} and role['instance_profiles_inventory_status'] == 'failed' and 'Tags' not in role
    assert [gap[:2] for gap in gaps] == [('denied', 'iam')]


USER, GROUP = unique_id('U', 'anna'), unique_id('G', 'staff')


def test_a_policy_and_what_it_is_attached_to():
    entities = {'PolicyUsers': [{'UserName': 'anna', 'UserId': USER}], 'PolicyRoles': [], 'PolicyGroups': [
        {'GroupName': 'staff', 'GroupId': GROUP}, {'GroupName': 'all', 'GroupId': GROUP + '2'}]}
    service, gaps, _ = collect(policies={'reader': {'document': READ}}, answers={'ListEntitiesForPolicy': entities})
    assert gaps == [] and list(service['policies'].values()) == [{
        'id': unique_id('ANPA', 'reader'), 'name': 'reader', 'arn': arn('policy', 'reader'), 'management': 'Customer',
        'PolicyDocument': {'Version': '2012-10-17', 'Statement': [
            {'Effect': 'Allow', 'Action': 's3:GetObject', 'Resource': 'arn:aws:s3:::reports/*'}]},
        'attachment_count': 1, 'permissions_boundary_usage_count': None,
        'attached_to': {'users': [{'name': 'anna', 'id': USER}],
                        'groups': [{'name': 'staff', 'id': GROUP}, {'name': 'all', 'id': GROUP + '2'}]}}]


def test_a_refused_list_of_attachments_is_unknown():
    service, gaps, _ = collect(policies={'reader': {'document': READ}}, answers={'ListEntitiesForPolicy': denied()})
    assert [policy['attached_to'] for policy in service['policies'].values()] == [None]
    assert [gap[:2] for gap in gaps] == [('denied', 'iam')]


def test_policies_of_aws_are_told_apart():
    listing = {'Policies': [{'PolicyName': 'ReadOnly', 'PolicyId': unique_id('ANPA', 'readonly'),
                             'Arn': 'arn:aws:iam::aws:policy/ReadOnly', 'DefaultVersionId': 'v3'}], 'IsTruncated': False}
    asked = []

    def version(request):
        asked.append(request)
        return {'PolicyVersion': {'Document': READ}}
    service, _, _ = collect(answers={'ListPolicies': listing, 'GetPolicyVersion': version, 'ListEntitiesForPolicy': {}})
    assert [policy['management'] for policy in service['policies'].values()] == ['AWS']
    assert asked == [{'PolicyArn': 'arn:aws:iam::aws:policy/ReadOnly', 'VersionId': 'v3'}]


@pytest.mark.parametrize('kind', ['Users', 'Groups', 'Roles', 'Policies'])
def test_a_refused_list_is_a_gap_and_the_others_stay(kind):
    service, gaps, _ = collect(
        users={'anna': {}}, groups={'staff': {}}, roles={'job': {'trust': LAMBDA}}, policies={'reader': {'document': READ}},
        answers={'List' + kind: denied()})
    assert {name: len(service[name]) for name in ('users', 'groups', 'roles', 'policies')} == {
        name: int(name != kind.lower()) for name in ('users', 'groups', 'roles', 'policies')}
    assert [gap[:2] for gap in gaps] == [('denied', 'iam')]


@pytest.mark.parametrize('answer, expected', [
    (error('NoSuchEntity', 404), {
        'collection_status': 'absent', 'MinimumPasswordLength': '1', 'RequireUppercaseCharacters': False,
        'RequireLowercaseCharacters': False, 'RequireNumbers': False, 'RequireSymbols': False,
        'PasswordReusePrevention': False, 'ExpirePasswords': False}),
    (denied(), {'collection_status': 'failed'}),
    ({'PasswordPolicy': {'MinimumPasswordLength': 14, 'ExpirePasswords': False, 'MaxPasswordAge': 90,
                         'PasswordReusePrevention': 5}},
     {'collection_status': 'success', 'MinimumPasswordLength': 14, 'ExpirePasswords': True, 'MaxPasswordAge': 90,
      'PasswordReusePrevention': True, 'PreviousPasswordPrevented': 5}),
    ({'PasswordPolicy': {'MinimumPasswordLength': 8, 'ExpirePasswords': False}},
     {'collection_status': 'success', 'MinimumPasswordLength': 8, 'ExpirePasswords': False,
      'PasswordReusePrevention': False})],
    ids=['no policy', 'refused', 'strict', 'weak'])
def test_the_password_policy(answer, expected):
    service, _, _ = collect(answers={'GetAccountPasswordPolicy': answer})
    assert dict(service['password_policy']) == expected and service['password_policy_count'] == 0


@pytest.mark.parametrize('answer, status', [
    (error('ResourceNotFoundException', 404), 'missing'), (denied(), 'unknown'),
    ({'AlternateContact': {'EmailAddress': 'security@example.com'}}, 'configured')])
def test_the_security_contact_is_a_status_and_no_address(monkeypatch, answer, status):
    monkeypatch.setitem(DEFAULTS, 'account:GetAlternateContact', answer)
    service, _, _ = collect()
    assert service['security_contacts'] == {'security': {
        'id': 'security', 'name': 'Security alternate contact', 'security_contact_status': status}}
    assert 'example.com' not in str(service)
