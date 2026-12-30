"""Who is let in by a statement for everyone with a condition: the definition of ticket 76 (D-20), "public" as AWS means it."""
import datetime

import pytest

from piarun.model import freeze
from piarun.rules.answers import Truth
from piarun.rules.operators import ask


NOW = datetime.datetime(2026, 12, 26, tzinfo=datetime.timezone.utc)
ACCOUNT = '111111111111'


def truth(**statement):
    return ask('allowsEveryone', freeze({'Effect': 'Allow', 'Principal': '*', **statement}), '', NOW).truth


LIMITS = [
    {'StringEquals': {'aws:SourceVpc': 'vpc-1'}}, {'StringEquals': {'AWS:sourcevpce': ['vpce-1', 'vpce-2']}},
    {'StringEqualsIgnoreCase': {'aws:PrincipalOrgID': 'o-abc123'}},
    {'StringLike': {'aws:PrincipalOrgPaths': 'o-abc123/r-1/*'}},
    {'ForAnyValue:StringLike': {'aws:PrincipalOrgPaths': ['o-abc123/*']}},
    {'ArnLike': {'aws:PrincipalArn': f'arn:aws:iam::{ACCOUNT}:role/*'}}, {'StringEquals': {'aws:SourceAccount': ACCOUNT}},
    {'IpAddress': {'aws:SourceIp': '198.51.100.0/24'}}, {'IpAddress': {'aws:SourceIp': ['10.0.0.0/8', '2001:db8::/32']}},
    {'IpAddress': {'aws:SourceIp': ['8.8.8.0/24', '8.0.0.0/8', '2600::/32']}}, {'IpAddress': {'aws:SourceIp': 'fc00::/7'}},
    {'Bool': {'aws:SecureTransport': 'true'}, 'StringEquals': {'aws:SourceVpc': 'vpc-1'}},
    {'Unreadable': 'x', 'StringEquals': {'aws:SourceVpc': 'vpc-1'}},
    {'ArnLike': {'aws:SourceArn': f'arn:aws:sns:*:{ACCOUNT}:*'}}, {'ArnEquals': {'aws:SourceArn': f'arn:aws:sns:eu-*:{ACCOUNT}:x'}},
    {'ForAnyValue:ArnLike': {'aws:SourceArn': [f'arn:aws:sns:*:{ACCOUNT}:*', f'arn:aws:sqs:eu-west-1:{ACCOUNT}:*']}}]
OPEN = [
    {}, None, {'ArnLike': {'aws:SourceArn': 'arn:aws:sns:*:*:x'}}, {'Bool': {'aws:SecureTransport': 'true'}},
    {'StringEquals': {'s3:x-amz-acl': 'private'}},
    {'StringLike': {'aws:SourceVpc': '*'}}, {'StringLike': {'aws:SourceVpc': 'vpc-?'}},
    {'StringEquals': {'aws:SourceVpc': ['vpc-1', '*']}}, {'StringEquals': {'aws:SourceVpc': []}},
    {'StringEquals': {'aws:userid': '${aws:userid}'}}, {'StringEquals': {'aws:SourceVpc': ''}},
    {'StringLike': {'aws:PrincipalArn': f'arn:aws:iam::{ACCOUNT}:user/${{aws:username}}'}},
    {'StringNotEquals': {'aws:SourceVpc': 'vpc-1'}}, {'StringEqualsIfExists': {'aws:SourceVpc': 'vpc-1'}},
    {'ForAllValues:StringEquals': {'aws:PrincipalOrgID': 'o-abc123'}}, {'NotIpAddress': {'aws:SourceIp': '198.51.100.0/24'}},
    {'IpAddress': {'aws:SourceIp': '0.0.0.0/0'}}, {'IpAddress': {'aws:SourceIp': '0.0.0.0/1'}},
    {'IpAddress': {'aws:SourceIp': ['198.51.100.0/24', '::/0']}}, {'IpAddress': {'aws:VpcSourceIp': '10.0.0.0/8'}},
    {'IpAddress': {'aws:SourceIp': '64.0.0.0/7'}}, {'IpAddress': {'aws:SourceIp': '2600::/31'}},
    {'IpAddress': {'aws:SourceIp': []}},
    {'StringLike': {'aws:SourceArn': f'arn:aws:sns:*:{ACCOUNT}:*'}},  # Here "*" also matches ":" and another account.
    {'ArnLike': {'aws:SourceArn': 'arn:aws:sns:*:1111*:*'}}, {'ArnLike': {'aws:SourceArn': f'arn:aws:*:*:{ACCOUNT}:*'}},
    {'ArnLike': {'aws:SourceArn': 'arn:aws:s3:*:*:bucket'}}, {'ArnLike': {'aws:SourceArn': f'arn:aws:sns:*:*:{ACCOUNT}:x'}},
    {'ArnLike': {'aws:SourceArn': [f'arn:aws:sns:*:{ACCOUNT}:*', 'arn:aws:sns:*:*:*']}},
    {'ArnLike': {'aws:PrincipalArn': f'arn:aws:iam:*:{ACCOUNT}:user/${{aws:username}}'}}]


@pytest.mark.parametrize('condition', LIMITS, ids=str)
def test_a_fixed_caller_or_network_is_a_limit(condition):
    assert truth(Condition=condition) is Truth.NOT_MET


@pytest.mark.parametrize('condition', OPEN, ids=str)
def test_everything_else_is_none(condition):
    assert truth(Condition=condition) is Truth.MET


@pytest.mark.parametrize('condition', ['x', [], {'StringEquals': 'x'}, {'IpAddress': {'aws:SourceIp': 'x'}},
                                       {'StringEquals': {'aws:SourceVpc': [7]}}], ids=str)
def test_a_condition_that_cannot_be_read_is_unknown(condition):
    assert truth(Condition=condition) is Truth.UNKNOWN


@pytest.mark.parametrize('principal, expected', [
    ('*', Truth.MET), ({'AWS': '*'}, Truth.MET), ({'AWS': [ACCOUNT, '*']}, Truth.MET), (['*'], Truth.MET),
    ({'AWS': ACCOUNT}, Truth.NOT_MET), ({'Service': 'sns.amazonaws.com'}, Truth.NOT_MET), (ACCOUNT, Truth.NOT_MET),
    ({'AWS': 'arn:aws:iam::*:root'}, Truth.NOT_MET), (None, Truth.UNKNOWN), ({'AWS': None}, Truth.UNKNOWN), ({}, Truth.NOT_MET),
    (7, Truth.UNKNOWN), ({'AWS': {'x': 1}}, Truth.UNKNOWN)])
def test_who_is_everyone(principal, expected):
    assert truth(Principal=principal) is expected
