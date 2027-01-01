"""Which conditions limit what a policy without a principal allows (decision C of E-68, and E-86).

The keys, read on 2026-12-31: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html
"""
import pytest

from piarun.rules.answers import Undecided
from piarun.rules.limits import allows_every_request


ROLE = 'arn:aws:iam::111122223333:role/deploy'
LIMITS = [
    {'StringEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}},
    {'StringEquals': {'IAM:passedtoservice': ['ec2.amazonaws.com', 'ecs-tasks.amazonaws.com']}},
    {'StringLike': {'iam:PassedToService': '*.amazonaws.com'}},
    {'ForAnyValue:StringEquals': {'aws:CalledVia': 'cloudformation.amazonaws.com'}},
    {'StringEquals': {'kms:ViaService': 's3.eu-west-1.amazonaws.com'}},
    {'ArnLike': {'iam:AssociatedResourceArn': 'arn:aws:ec2:eu-west-1:111122223333:instance/*'}},
    {'Bool': {'aws:SecureTransport': 'true'}, 'StringEquals': {'aws:CalledViaLast': 'athena.amazonaws.com'}},
]
NO_LIMITS = [
    # Every request of the identity has the same account, organization and ARN.
    {'StringEquals': {'aws:PrincipalAccount': '111122223333'}},
    {'StringEquals': {'aws:PrincipalOrgID': 'o-example'}},
    {'ForAnyValue:StringLike': {'aws:PrincipalOrgPaths': 'o-example/*'}},
    {'StringEquals': {'aws:PrincipalArn': ROLE}},
    {'ArnEquals': {'aws:PrincipalArn': ROLE}},
    {'StringEquals': {'aws:SourceIdentity': 'anna'}},
    # Every value meets it, alone or beside others.
    {'StringLike': {'iam:PassedToService': '*'}},
    {'StringLike': {'iam:PassedToService': ['ec2.amazonaws.com', '*']}},
    {'ArnLike': {'aws:SourceArn': '*'}},
    {'StringEquals': {'iam:PassedToService': []}},
    # Met without the key, or by every other value.
    {'StringEqualsIfExists': {'iam:PassedToService': 'ec2.amazonaws.com'}},
    {'ForAllValues:StringEquals': {'aws:CalledVia': 'cloudformation.amazonaws.com'}},
    {'StringNotEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}},
    # It says how somebody signs in or from where, and still allows everything.
    {'Bool': {'aws:MultiFactorAuthPresent': 'true'}},
    {'IpAddress': {'aws:SourceIp': '203.0.113.0/24'}},
    {},
]


@pytest.mark.parametrize('condition', LIMITS, ids=str)
def test_a_key_that_only_some_requests_have_is_a_limit(condition):
    assert not allows_every_request({'Condition': condition}, '')


@pytest.mark.parametrize('condition', NO_LIMITS, ids=str)
def test_other_conditions_still_allow_everything(condition):
    assert allows_every_request({'Condition': condition}, '')


@pytest.mark.parametrize('statement', [{}, {'Condition': None}])
def test_without_a_condition_nothing_is_limited(statement):
    assert allows_every_request(statement, '')


@pytest.mark.parametrize('statement', [
    'x', {'Condition': 'x'}, {'Condition': {'StringEquals': 'x'}},
    {'Condition': {'StringEquals': {'iam:PassedToService': 7}}}])
def test_what_cannot_be_read_is_unknown(statement):
    with pytest.raises(Undecided):
        allows_every_request(statement, '')
