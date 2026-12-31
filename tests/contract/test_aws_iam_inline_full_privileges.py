"""An inline policy that allows everything has a finding of its own (X-113, E-87).

The expected answers come from the elements of a policy:
https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements.html
"""
import json

import pytest

from tests.contract.aws_account import ACCOUNT
from tests.contract.declared import PRODUCT
from tests.contract.test_aws_iam_repairs import WITH_MFA, inline, managed, only, outcomes


RULE, MANAGED = 'iam-inline-policy-allows-full-privileges', 'iam-managed-policy-allows-full-privileges'
KINDS = ('user', 'group', 'role')
EVERYTHING = {'Action': '*', 'Resource': '*'}


def every_kind(answer, data):
    return outcomes(RULE, data) == {f'iam-inline-{kind}-policy-allows-full-privileges': [answer] for kind in KINDS}


@pytest.mark.parametrize('statement, expected', [
    (EVERYTHING, 'insecure'), ({'Action': ['*'], 'Resource': ['*']}, 'insecure'),
    ({'Action': ['s3:*', '*:*'], 'Resource': ['arn:aws:s3:::reports', '*']}, 'insecure'),
    ({'Action': '*', 'Resource': 'arn:aws:s3:::reports/*'}, 'secure'), ({'Action': 's3:*', 'Resource': '*'}, 'secure'),
    ({'Action': [], 'Resource': '*'}, 'secure'), ({'Action': '*', 'Resource': []}, 'secure'),
    ({**EVERYTHING, 'Effect': 'Deny'}, 'secure'), ({'NotAction': 'iam:*', 'Resource': '*'}, 'secure'),
    ({'Action': '*', 'NotResource': 'arn:aws:s3:::reports'}, 'unknown'), ({'Action': '*'}, 'unknown'),
    ({'Action': '*', 'Resource': None}, 'unknown'), ({**EVERYTHING, 'Effect': None}, 'unknown')])
def test_every_action_on_every_resource(statement, expected):
    assert every_kind(expected, inline(**statement))
    assert only(MANAGED, managed(**statement)) == expected  # The same statement in a managed policy.


@pytest.mark.parametrize('condition, expected', [
    ({'Bool': WITH_MFA}, 'insecure'), ({'StringEquals': {'aws:PrincipalAccount': ACCOUNT}}, 'insecure'),
    ({'StringLike': {'iam:PassedToService': '*'}}, 'insecure'),
    ({'StringEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}}, 'secure')])
def test_only_a_condition_about_the_request_limits_the_statement(condition, expected):
    assert every_kind(expected, inline(**EVERYTHING, Condition=condition))
    assert only(MANAGED, managed(**EVERYTHING, Condition=condition)) == expected


def test_a_policy_of_a_service_linked_role_is_no_exception():
    data = inline(**EVERYTHING)
    role = data['iam']['roles']['one']
    role.update(path='/aws-service-role/example.amazonaws.com/',
                arn=f'arn:aws:iam::{ACCOUNT}:role/aws-service-role/example.amazonaws.com/one')
    assert every_kind('insecure', data)


def test_an_identity_without_an_inline_policy_has_no_item():
    data = {'iam': {kind: {'one': {'inline_policies': {}}} for kind in ('users', 'groups', 'roles')}}
    assert list(outcomes(RULE, data).values()) == [[], [], []]


@pytest.mark.parametrize('ruleset', ['default', 'detailed'])
def test_the_rule_is_on_for_every_kind_of_identity(ruleset):
    text = (PRODUCT / f'providers/aws/rules/rulesets/{ruleset}.json').read_text(encoding='utf-8')
    entries = json.loads(text)['rules'][f'{RULE}.json']
    assert sorted(entry['args'] for entry in entries) == [[kind] for kind in sorted(KINDS)]
    assert {(entry['enabled'], entry['level']) for entry in entries} == {(True, 'danger')}
