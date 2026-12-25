"""X-19 and X-22: whether the conditions of a resource policy keep everyone out.

Expectations follow the evaluation of conditions in IAM: a Deny applies only when all of its conditions are met, and a negated
operator is also met when the key is absent.
https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html
https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-resource-policies-examples.html
"""
import json

import pytest

from ScoutSuite.providers.aws.resources.public_policy import allows_everyone
from tests import test_p6e_api_gateway as api_gateway, test_p6e_opensearch as opensearch
from tests.test_p6b_danger_rules import evaluate


ALLOW = {'Effect': 'Allow', 'Principal': {'AWS': '*'}, 'Action': 'es:*', 'Resource': 'arn:aws:es:us-east-1:111111111111:domain/a/*'}
NOT_ENCRYPTED = {'Bool': {'aws:SecureTransport': 'false'}}
OTHER_NETWORK = {'NotIpAddress': {'aws:SourceIp': ['192.0.2.0/24']}}
# What is left after the Deny: nobody without a fixed network, organization or account.
LIMITED = [
    OTHER_NETWORK, {'NotIpAddressIfExists': {'AWS:sourceip': '192.0.2.0/24'}},
    {'StringNotEquals': {'aws:SourceVpce': 'vpce-1'}}, {'StringNotEqualsIfExists': {'aws:PrincipalOrgID': 'o-abcdefghij'}},
    {'StringNotLike': {'aws:PrincipalArn': 'arn:aws:iam::111111111111:role/*'}},
    # Denied is only who fails both, so a caller has one of the two.
    {**OTHER_NETWORK, 'StringNotEquals': {'aws:SourceVpc': 'vpc-1'}}]
STILL_OPEN = [
    NOT_ENCRYPTED, {'BoolIfExists': {'aws:SecureTransport': ['false']}}, {'Bool': {'aws:SecureTransport': False}},
    {'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}, {'StringEquals': {'aws:SourceVpce': 'vpce-1'}},
    # Callers from other networks are denied only without TLS.
    {**OTHER_NETWORK, **NOT_ENCRYPTED}]
UNDECIDED = [
    {'StringNotLike': {'aws:UserAgent': 'internal*'}}, {'BoolIfExists': {'aws:MultiFactorAuthPresent': 'false'}},
    {'NotIpAddress': {'aws:SourceIp': '0.0.0.0/0'}}, {'IpAddress': {'aws:SourceIp': '0.0.0.0/0'}},
    {'StringEqualsIfExists': {'aws:SourceVpce': 'vpce-1'}}, {'ForAnyValue:StringNotEquals': {'aws:PrincipalOrgID': 'o-abcdefghij'}},
    {'Bool': {'aws:SecureTransport': 'true'}}, {'StringNotEquals': {'aws:SourceVpce': []}}, {'Bool': 'malformed'}, 'malformed']


def deny(condition, **changes):
    return {**ALLOW, 'Effect': 'Deny', 'Condition': condition, **changes}


@pytest.mark.parametrize('condition, everyone', [(c, False) for c in LIMITED] + [(c, True) for c in STILL_OPEN] + [
    (c, None) for c in UNDECIDED], ids=str)
def test_only_a_deny_for_all_other_callers_makes_a_policy_restricted(condition, everyone):
    assert allows_everyone({'Statement': [ALLOW, deny(condition)]}) is everyone
    assert allows_everyone({'Statement': [deny(condition), ALLOW]}) is everyone


@pytest.mark.parametrize('changes, everyone', [
    ({'Action': '*', 'Resource': '*'}, False), ({'Action': ['s3:*', 'ES:*']}, False), ({'NotPrincipal': {'AWS': '111111111111'}}, False),
    # The Deny leaves some actions or resources alone, or names only one caller.
    ({'Action': 'es:ESHttpDelete'}, None), ({'Action': 'es:?'}, None), ({'Resource': 'arn:aws:es:us-east-1:111111111111:domain/b/*'}, None),
    ({'Principal': {'AWS': 'arn:aws:iam::111111111111:role/a'}}, True)])
def test_a_deny_limits_only_what_it_covers(changes, everyone):
    row = deny(OTHER_NETWORK, **changes)
    if 'NotPrincipal' in row:
        del row['Principal']
    assert allows_everyone({'Statement': [ALLOW, row]}) is everyone


@pytest.mark.parametrize('element, value', [('Action', 'es:ESHttpGet'), ('Resource', 'arn:aws:es:us-east-1:111111111111:domain/b/*')])
def test_everything_but_something_is_covered_only_by_a_deny_for_everything(element, value):
    def turned(row):
        return {**{key: field for key, field in row.items() if key != element}, 'Not' + element: value}
    assert allows_everyone({'Statement': [ALLOW, turned(deny(OTHER_NETWORK))]}) is None
    assert allows_everyone({'Statement': [turned(ALLOW), deny(OTHER_NETWORK)]}) is None
    assert allows_everyone({'Statement': [turned(ALLOW), deny(OTHER_NETWORK, **{element: '*'})]}) is False


def test_the_names_of_resources_are_case_sensitive():
    assert allows_everyone({'Statement': [ALLOW, deny(OTHER_NETWORK, Resource=ALLOW['Resource'].replace('domain/a', 'domain/A'))]}) is None


def test_a_policy_can_have_one_statement_without_a_list():
    assert allows_everyone({'Statement': ALLOW}) is True
    assert allows_everyone({'Statement': {**{key: ALLOW[key] for key in ('Effect', 'Action')}, 'NotPrincipal': {'AWS': '1'}}}) is True
    assert allows_everyone({'Statement': 'malformed'}) is None and allows_everyone(None) is None


def test_one_open_statement_is_enough_and_each_deny_counts():
    read = {**ALLOW, 'Action': 'es:ESHttpGet'}
    assert allows_everyone({'Statement': [ALLOW, deny(NOT_ENCRYPTED), deny(OTHER_NETWORK)]}) is False
    assert allows_everyone({'Statement': [{**ALLOW, 'Action': 'es:ESHttpPut'}, read, deny(OTHER_NETWORK, Action='es:ESHttpPut')]}) is None
    assert allows_everyone({'Statement': [read, deny(UNDECIDED[0], Principal={'AWS': '111111111111'})]}) is True
    assert allows_everyone({'Statement': [deny(NOT_ENCRYPTED)]}) is False


@pytest.mark.parametrize('condition, everyone', [
    ({'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}, False), ({'StringEquals': {'aws:PrincipalOrgID': 'o-abcdefghij'}}, False),
    ({'Bool': {'aws:SecureTransport': 'true'}, 'StringEquals': {'aws:SourceVpce': 'vpce-1'}}, False),
    ({'Bool': {'aws:SecureTransport': 'true'}}, True), ({'IpAddress': {'aws:SourceIp': ['0.0.0.0/1', '128.0.0.0/1']}}, True),
    ({'StringLike': {'aws:Referer': 'https://example.com/*'}}, True), (OTHER_NETWORK, True),
    ({'StringEqualsIfExists': {'aws:SourceVpce': 'vpce-1'}}, True), ({'Bool': 'malformed'}, None), ('malformed', None)], ids=str)
def test_only_a_fixed_caller_limits_an_allow(condition, everyone):
    allow = {**ALLOW, 'Condition': condition}
    assert allows_everyone({'Statement': [allow]}) is everyone
    assert allows_everyone({'Statement': [allow, deny(NOT_ENCRYPTED)]}) is everyone
    assert allows_everyone({'Statement': [allow, ALLOW]}) is True


def test_a_deny_closes_an_allow_whose_condition_limits_nobody():
    encrypted = {**ALLOW, 'Condition': {'Bool': {'aws:SecureTransport': 'true'}}}
    assert allows_everyone({'Statement': [encrypted, deny(OTHER_NETWORK)]}) is False
    assert allows_everyone({'Statement': [encrypted, deny(UNDECIDED[0])]}) is None


def test_a_deny_without_condition_is_not_judged():
    absolute = {key: value for key, value in deny(None).items() if key != 'Condition'}
    assert allows_everyone({'Statement': [absolute]}) is False
    assert allows_everyone({'Statement': [ALLOW, absolute]}) is True


def test_everyone_beside_a_named_principal_is_everyone():
    assert allows_everyone({'Statement': [{**ALLOW, 'Principal': {'AWS': ['111111111111', '*']}}]}) is True
    assert allows_everyone({'Statement': [{**ALLOW, 'Principal': {'AWS': ['111111111111', '222222222222']}}]}) is False


RULES = [('opensearch-domain-open-to-everyone', lambda rows: opensearch.domain(statements=rows), opensearch.EVERYONE),
         ('apigateway-api-without-authorization', lambda rows: api_gateway.rest(statements=rows), api_gateway.OPEN)]


@pytest.mark.parametrize('rule, account, allow', RULES, ids=[rule for rule, *_ in RULES])
def test_the_rules_report_an_open_policy_that_only_asks_for_encryption(rule, account, allow, tmp_path):
    def finding(condition, effect='Deny'):
        services = account([allow, {**allow, 'Effect': 'Deny', 'Condition': condition}] if effect == 'Deny' else [
            {**allow, 'Condition': condition}])
        row, = evaluate(rule, json.loads(json.dumps(services, default=str)), tmp_path).values()
        return row['flagged_items'], row.get('assessment_status', 'complete')
    assert finding(NOT_ENCRYPTED) == (1, 'complete')
    assert finding(OTHER_NETWORK) == (0, 'complete')
    assert finding(UNDECIDED[0]) == (0, 'incomplete')
    assert finding({'Bool': {'aws:SecureTransport': 'true'}}, 'Allow') == (1, 'complete')
    assert finding({'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}, 'Allow') == (0, 'complete')
