"""Answers that the owner repaired with ticket 33 (E-86): X-109 to X-112, X-114 to X-116, and the conditions of policies.

The expected answers come from the pages of AWS that the list of disagreements names.
"""
import json

import pytest

from tests.contract.aws_account import ACCOUNT, OTHER_ACCOUNT, days_ago
from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.fixtures import rules_folder


RULESET = json.loads((rules_folder('aws') / 'rulesets/default.json').read_text(encoding='utf-8'))['rules']
READER = product_reader('aws')[1]
OLD, FRESH = days_ago(200).isoformat(), days_ago(5).isoformat()
ROOT = '<root_account>'
PARTNER = {'AWS': f'arn:aws:iam::{OTHER_ACCOUNT}:root'}
WITH_MFA = {'aws:MultiFactorAuthPresent': 'true'}


def outcomes(rule, data):
    """{rule ID: outcomes of its items}, for the entries that the default ruleset has for this file."""
    entries = {f'{rule}.json': [{**entry, 'enabled': True} for entry in RULESET[f'{rule}.json']]}
    results = evaluate(READER.read({'rules': entries}, 'synthetic'), inventory_of(data))
    return {name: [item.outcome.value for item in result.items] for name, result in results.items()}


def only(rule, data):
    """The outcome of the only item. All entries of the rule have to agree."""
    (answer,), = {tuple(answers) for answers in outcomes(rule, data).values()}
    return answer


def reported(name, **values):
    """One row of the credential report, as the collector leaves it: no date is None."""
    keys = {f'{kind}_{number}_active': 'false' for kind in ('access_key', 'cert') for number in (1, 2)}
    dates = dict.fromkeys(('password_last_used', 'password_last_changed', *(
        f'access_key_{number}_last_{what}' for number in (1, 2) for what in ('used_date', 'rotated'))))
    row = {'name': name, 'user': name, 'partition': 'aws', 'password_enabled': 'false', 'mfa_active': 'false',
           'mfa_active_hardware': False, **keys, **dates, **values}
    return {'iam': {'credential_reports': {'row': row}}}


def managed(partition='aws', owner=ACCOUNT, path='', **statement):
    policy = {'arn': f'arn:{partition}:iam::{owner}:policy/{path}p', 'name': 'p',
              'PolicyDocument': {'Statement': [{'Effect': 'Allow', **statement}]}}
    return {'iam': {'policies': {'P': policy}}}


def inline(**statement):
    policy = {'name': 'p', 'PolicyDocument': {'Statement': [{'Effect': 'Allow', **statement}]}}
    return {'iam': {kind: {'one': {'inline_policies': {'p': policy}}} for kind in ('users', 'groups', 'roles')}}


def trusting(principal, **statement):
    document = {'Statement': [{'Effect': 'Allow', 'Principal': principal, 'Action': 'sts:AssumeRole', **statement}]}
    return {'iam': {'roles': {'R': {'assume_role_policy': {'PolicyDocument': document}}}}}


@pytest.mark.parametrize('values, expected', [
    ({'password_enabled': 'true', 'password_last_changed': OLD}, 'insecure'),  # X-109: never used.
    ({'password_enabled': 'true', 'password_last_changed': FRESH}, 'secure'),
    ({'password_enabled': 'true', 'password_last_used': OLD, 'password_last_changed': FRESH}, 'insecure'),
    ({'password_enabled': 'true', 'password_last_used': FRESH, 'password_last_changed': OLD}, 'secure'),
    ({'password_enabled': 'true'}, 'unknown'),
    ({'password_enabled': 'false', 'password_last_changed': OLD}, 'secure'),
    ({'access_key_1_active': 'true', 'access_key_1_last_rotated': OLD}, 'insecure'),
    ({'access_key_2_active': 'true', 'access_key_2_last_rotated': OLD}, 'insecure'),
    ({'access_key_2_active': 'true', 'access_key_2_last_rotated': FRESH}, 'secure'),
    ({'access_key_1_active': 'true', 'access_key_1_last_used_date': FRESH, 'access_key_1_last_rotated': OLD}, 'secure'),
    ({'access_key_1_active': 'false', 'access_key_1_last_rotated': OLD}, 'secure')])
def test_a_credential_that_was_never_used_counts_from_the_day_it_was_made(values, expected):
    assert only('iam-unused-credentials-not-disabled', reported('anna', **values)) == expected


@pytest.mark.parametrize('enabled', ['true', 'false', 'not_supported'])
def test_an_unused_password_of_the_root_user_is_no_finding(enabled):
    values = {'password_enabled': enabled, 'password_last_used': OLD, 'password_last_changed': OLD}
    assert only('iam-unused-credentials-not-disabled', reported(ROOT, **values)) == 'secure'  # X-110
    assert only('iam-unused-credentials-not-disabled', reported(
        ROOT, **values, access_key_1_active='true', access_key_1_last_used_date=OLD)) == 'insecure'


@pytest.mark.parametrize('rule', ['iam-root-account-no-mfa', 'iam-root-account-no-hardware-mfa'])
@pytest.mark.parametrize('values, expected', [
    ({}, 'secure'), ({'password_enabled': 'FALSE'}, 'secure'),  # X-111: nobody can sign in.
    ({'password_enabled': 'true'}, 'insecure'), ({'password_enabled': 'TRUE'}, 'insecure'),
    ({'password_enabled': 'not_supported'}, 'insecure'), ({'password_enabled': None}, 'insecure'),
    ({'access_key_1_active': 'true'}, 'insecure'), ({'access_key_2_active': 'true'}, 'insecure'),
    ({'cert_1_active': 'true'}, 'insecure'), ({'cert_2_active': 'true'}, 'insecure'),
    ({'access_key_2_active': None}, 'unknown'), ({'cert_1_active': None, 'cert_2_active': 'true'}, 'insecure'),
    ({'password_enabled': 'true', 'mfa_active': 'true', 'mfa_active_hardware': True}, 'secure'),
    ({'password_enabled': 'true', 'partition': 'aws-us-gov'}, 'secure')])
def test_a_root_user_needs_mfa_only_with_a_credential(rule, values, expected):
    assert only(rule, reported(ROOT, **values)) == expected


def test_a_virtual_device_of_the_root_user_is_no_hardware():
    values = {'password_enabled': 'true', 'mfa_active': 'true'}
    assert only('iam-root-account-no-mfa', reported(ROOT, **values)) == 'secure'
    assert only('iam-root-account-no-hardware-mfa', reported(ROOT, **values)) == 'insecure'
    assert only('iam-root-account-no-hardware-mfa', reported(ROOT, **values, mfa_active_hardware=None)) == 'unknown'


@pytest.mark.parametrize('condition, expected', [
    (None, 'insecure'), ({'Bool': WITH_MFA}, 'secure'), ({'BoolIfExists': WITH_MFA}, 'insecure'),  # X-112
    ({'Bool': {'aws:MultiFactorAuthPresent': 'false'}}, 'insecure'),
    ({'BoolIfExists': WITH_MFA, 'StringEquals': {'sts:ExternalId': 'synthetic'}}, 'secure'),
    ({'StringLike': {'sts:ExternalId': 'synthetic-*'}}, 'secure'), ({'StringEquals': {'sts:ExternalId': ''}}, 'insecure'),
    ({'StringEquals': {'aws:PrincipalOrgID': 'o-example'}}, 'insecure')])
def test_a_role_for_another_account_asks_for_mfa_or_an_external_id(condition, expected):
    more = {} if condition is None else {'Condition': condition}
    assert only('iam-assume-role-lacks-external-id-and-mfa', trusting(PARTNER, **more)) == expected
    assert only('iam-assume-role-lacks-external-id-and-mfa', trusting({'AWS': ACCOUNT}, **more)) == 'secure'


@pytest.mark.parametrize('condition, expected', [
    (None, 'insecure'), ({'StringEquals': {'sts:ExternalId': 'synthetic'}}, 'insecure'),
    ({'StringEquals': {'aws:PrincipalOrgID': 'o-example'}}, 'secure'), ({'StringLike': {'aws:PrincipalArn': '*'}}, 'insecure'),
    ({'IpAddress': {'aws:SourceIp': '203.0.113.0/24'}}, 'secure'), ({'IpAddress': {'aws:SourceIp': '0.0.0.0/0'}}, 'insecure'),
    ({'ForAnyValue:StringEquals': {'aws:CalledVia': 'athena.amazonaws.com'}}, 'insecure')])
def test_a_role_that_trusts_everyone(condition, expected):
    more = {} if condition is None else {'Condition': condition}
    assert only('iam-assume-role-policy-allows-all', trusting({'AWS': '*'}, **more)) == expected
    assert only('iam-assume-role-policy-allows-all', trusting(PARTNER, **more)) == 'secure'


@pytest.mark.parametrize('condition, expected', [
    (None, 'insecure'), ({'StringEquals': {'aws:PrincipalOrgID': 'o-example'}}, 'insecure'),
    ({'StringEquals': {'aws:PrincipalAccount': ACCOUNT}}, 'insecure'),
    ({'StringLike': {'iam:PassedToService': '*'}}, 'insecure'),
    ({'Bool': WITH_MFA}, 'insecure'), ({'StringEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}}, 'secure')])
def test_only_a_condition_about_the_request_limits_a_policy(condition, expected):
    more = {'Resource': ['*'], **({} if condition is None else {'Condition': condition})}
    assert only('iam-managed-policy-allows-full-privileges', managed(Action=['*'], **more)) == expected
    managed_ones = outcomes('iam-managed-policy-for-role', managed(Action=['iam:PassRole'], **more))
    assert managed_ones == {'iam-managed-policy-allows-iam-PassRole': [expected],
                            'iam-managed-policy-allows-sts-AssumeRole': ['secure']}
    inline_ones = outcomes('iam-inline-policy-for-role', inline(Action=['iam:PassRole'], **more))
    assert inline_ones == {f'iam-inline-{kind}-policy-allows-{action}': [expected if action == 'iam-PassRole' else 'secure']
                           for kind in ('user', 'group', 'role') for action in ('iam-PassRole', 'sts-AssumeRole')}


@pytest.mark.parametrize('statement, expected', [
    ({'Action': '*', 'Resource': '*'}, 'insecure'), ({'Action': ['s3:*', '*:*'], 'Resource': ['*']}, 'insecure'),
    ({'Action': '*', 'Resource': 'arn:aws:s3:::reports/*'}, 'secure'), ({'Action': 's3:*', 'Resource': '*'}, 'secure'),
    ({'Effect': 'Deny', 'Action': '*', 'Resource': '*'}, 'secure'), ({'Action': '*', 'NotResource': 'x'}, 'unknown')])
def test_full_privileges(statement, expected):
    assert only('iam-managed-policy-allows-full-privileges', managed(**statement)) == expected


@pytest.mark.parametrize('rule', ['iam-managed-policy-allows-full-privileges', 'iam-managed-policy-allows-NotActions',
                                  'iam-managed-policy-allows-non-sts-action'])
@pytest.mark.parametrize('partition', ['aws', 'aws-us-gov', 'aws-cn'])
def test_policies_of_service_linked_roles_are_left_out_in_every_partition(rule, partition):
    allowed = {'NotAction': 'iam:*', 'Resource': '*'} if rule.endswith('NotActions') else {'Action': '*', 'Resource': '*'}
    assert only(rule, managed(partition, 'aws', 'aws-service-role/', **allowed)) == 'secure'  # X-114
    assert only(rule, managed(partition, 'aws', **allowed)) == 'insecure'


@pytest.mark.parametrize('actions, expected', [
    ('iam:DeleteUser', 'insecure'), ('IAM:deleteuser', 'insecure'),  # X-116
    ('iam:Delete*', 'insecure'), ('iam:*', 'insecure'),
    ('*', 'insecure'), ('iam:SimulatePrincipalPolicy', 'insecure'), ('iam:ListGroupsForUser', 'insecure'),
    ('iam:*Group*', 'secure'), ('iam:AddUserToGroup', 'secure'), ('iam:DeleteGroup', 'secure'),
    ('iam:GenerateServiceLastAccessedDetails', 'secure'), ('s3:*', 'secure')])
@pytest.mark.parametrize('partition', ['aws', 'aws-us-gov', 'aws-cn'])
def test_a_refusal_for_a_group_does_not_protect_its_members(partition, actions, expected):
    group = f'arn:{partition}:iam::{ACCOUNT}:group/staff'
    rule = 'iam-lightspin-user-action-denied-for-group'
    assert only(rule, managed(Effect='Deny', Action=actions, Resource=group)) == expected
    assert only(rule, managed(Effect='Deny', Action=actions, Resource=group.replace('group/', 'user/'))) == 'secure'
    assert only(rule, managed(Action=actions, Resource=group)) == 'secure'


def test_a_refusal_without_its_actions_or_resource_is_unknown():
    rule, group = 'iam-lightspin-user-action-denied-for-group', f'arn:aws:iam::{ACCOUNT}:group/staff'
    assert only(rule, managed(Effect='Deny', Action=None, Resource=group)) == 'unknown'
    assert only(rule, managed(Effect='Deny', Action='iam:DeleteUser', Resource=None)) == 'unknown'


@pytest.mark.parametrize('service, expected', [
    ('ec2.amazonaws.com', 'insecure'), (['ec2.amazonaws.com'], 'insecure'), ('ec2.amazonaws.com.cn', 'insecure'),
    (['ssm.amazonaws.com', 'ec2.amazonaws.com'], 'insecure'), (['ssm.amazonaws.com'], 'secure')])
def test_a_role_for_ec2_is_found_in_a_list_of_services(service, expected):
    data = trusting({'Service': service})
    data['iam']['roles']['R'].update(instances_count=0, instances_inventory_status='complete')
    assert only('iam-ec2-role-without-instances', data) == expected  # X-115
    data['iam']['roles']['R'].update(instances_count=1)
    assert only('iam-ec2-role-without-instances', data) == 'secure'
