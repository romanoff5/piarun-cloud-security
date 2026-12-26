"""X-12: whether the condition of a bucket policy statement limits who may use it.

Expectations follow the section 'The meaning of "public"' of
https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html
"""
import pytest

from tests.rule_runs import decide


ORGANIZATION, ACCOUNT = 'o-abcdefghij', '111111111111'
LIMITED = [
    {'StringEquals': {'aws:PrincipalOrgID': ORGANIZATION}}, {'StringEquals': {'AWS:sourcevpce': ['vpce-1', 'vpce-2']}},
    {'StringEquals': {'aws:SourceVpc': 'vpc-1'}}, {'StringLike': {'aws:SourceAccount': ACCOUNT}},
    {'ArnLike': {'aws:SourceArn': f'arn:aws:cloudfront::{ACCOUNT}:distribution/*'}},
    {'ArnEquals': {'aws:SourceArn': 'arn:aws:s3:::one-bucket'}},
    {'StringLike': {'s3:DataAccessPointArn': f'arn:aws:s3:us-west-2:{ACCOUNT}:accesspoint/*'}},
    {'ForAnyValue:StringLike': {'aws:PrincipalOrgPaths': f'{ORGANIZATION}/r-1/ou-1/*'}},
    {'IpAddress': {'aws:SourceIp': ['192.0.2.0/24', '2001:db8::/32']}}, {'IpAddress': {'aws:SourceIp': '10.0.0.0/8'}},
    {'Bool': {'aws:SecureTransport': 'true'}, 'StringEquals': {'aws:SourceVpc': 'vpc-1'}},
]
OPEN = [
    {}, {'Bool': {'aws:SecureTransport': 'true'}}, {'StringLike': {'aws:Referer': 'https://example.com/*'}},
    {'StringLike': {'aws:SourceVpc': 'vpc-*'}}, {'StringLike': {'aws:PrincipalOrgID': 'o-*'}},
    {'StringEquals': {'aws:SourceVpce': ['vpce-1', '*']}}, {'StringEquals': {'aws:SourceAccount': '${aws:PrincipalAccount}'}},
    {'ArnLike': {'aws:SourceArn': 'arn:aws:sns:us-east-1:*:topic'}}, {'StringLike': {'aws:userid': 'AROAEXAMPLE:*'}},
    {'IpAddress': {'aws:SourceIp': '0.0.0.0/0'}}, {'IpAddress': {'aws:SourceIp': ['192.0.2.0/24', '0.0.0.0/1']}},
    {'IpAddress': {'aws:SourceIp': '2001::/16'}},
    # Everyone but one, or everyone whose request does not carry the key.
    {'StringNotEquals': {'aws:SourceVpce': 'vpce-1'}}, {'NotIpAddress': {'aws:SourceIp': '192.0.2.0/24'}},
    {'StringEqualsIfExists': {'aws:SourceVpce': 'vpce-1'}},
    {'ForAllValues:StringEquals': {'aws:PrincipalOrgID': ORGANIZATION}},
    {'Null': {'aws:SourceVpce': 'false'}}, {'StringEquals': {'aws:SourceVpce': []}},
]


@pytest.mark.parametrize('condition, everyone', [(c, False) for c in LIMITED] + [(c, True) for c in OPEN], ids=str)
def test_only_a_fixed_caller_limits_a_statement(condition, everyone):
    statement = {'Effect': 'Allow', 'Principal': '*', 'Action': 's3:GetObject', 'Condition': condition}
    assert decide(statement, 'allowsEveryone', '') is everyone


def test_a_statement_without_condition_allows_everyone_and_no_statement_is_unknown():
    assert decide({'Effect': 'Allow', 'Principal': '*', 'Action': '*'}, 'allowsEveryone', '') is True
    assert decide(None, 'allowsEveryone', '') is None


def test_a_limit_that_nobody_can_read_is_unknown():
    condition = {'IpAddress': {'aws:SourceIp': 'not a range'}}
    assert decide({'Effect': 'Allow', 'Principal': '*', 'Action': '*', 'Condition': condition}, 'allowsEveryone', '') is None
