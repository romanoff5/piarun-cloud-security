"""One answer for a form that AWS does not support: Allow together with NotPrincipal (X-100).

https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_notprincipal.html
"""
import pytest

from ScoutSuite.core.evidence.secretsmanager import classify_secret_policy_cross_account, classify_secret_policy_public
from piarun.providers.aws.resources.apigateway.apis import authorization_status
from piarun.providers.aws.resources.policy_exposure import analyze_policy
from piarun.providers.aws.resources.public_policy import allows_everyone as policy_allows_everyone
from piarun.rules.answers import Undecided
from piarun.rules.public import allows_everyone as rule_allows_everyone

OWN, OTHER = '111111111111', '222222222222'
READ = {'Action': 'es:ESHttpGet', 'Resource': '*'}
UNSUPPORTED = {**READ, 'Effect': 'Allow', 'NotPrincipal': {'AWS': OWN}}
OPEN = {**READ, 'Effect': 'Allow', 'Principal': '*'}
FOR_OTHER = {**READ, 'Effect': 'Allow', 'Principal': {'AWS': OTHER}}
OFFICE = {'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}
ORGANIZATION = {'StringEquals': {'aws:PrincipalOrgID': 'o-abcdefghij'}}


def rule_answer(*statements):
    """What a rule with `allowsEveryone` makes of the statements that allow something."""
    answers = set()
    for statement in statements:
        if statement['Effect'] == 'Allow':
            try:
                answers.add(rule_allows_everyone(statement, None))
            except Undecided:
                answers.add(None)
    return True if True in answers else None if None in answers else False


def answers(*statements):
    """(rules, API Gateway and OpenSearch, exposure of secrets, streams, event buses and clusters)"""
    policy = {'Statement': list(statements)}
    return rule_answer(*statements), policy_allows_everyone(policy), analyze_policy(policy, 'present', OWN)[0]


@pytest.mark.parametrize('condition', [None, {'Bool': {'aws:SecureTransport': 'true'}}, OFFICE, ORGANIZATION], ids=str)
@pytest.mark.parametrize('principal', [{'AWS': OWN}, {'AWS': '*'}, {'Service': 'lambda.amazonaws.com'}, '*'], ids=str)
def test_nobody_can_say_whom_it_lets_in(principal, condition):
    statement = {**UNSUPPORTED, 'NotPrincipal': principal, **({'Condition': condition} if condition else {})}
    assert answers(statement) == (None, None, 'unknown')


@pytest.mark.parametrize('others', [[OPEN, UNSUPPORTED], [UNSUPPORTED, OPEN]], ids=['before', 'after'])
def test_an_open_statement_beside_it_is_certain(others):
    assert answers(*others) == (True, True, 'public')


def test_a_known_other_account_stays_named():
    for statements in ([FOR_OTHER, UNSUPPORTED], [UNSUPPORTED, FOR_OTHER]):
        assert analyze_policy({'Statement': statements}, 'present', OWN) == ('unknown', [OTHER])


def test_a_denial_with_it_is_supported_and_opens_nothing():
    denial = {**UNSUPPORTED, 'Effect': 'Deny'}
    assert answers(denial) == (False, False, 'private')
    assert answers(denial, OPEN)[0::2] == (True, 'public')


def test_a_denial_of_all_but_fixed_callers_closes_it():
    outside = {**READ, 'Effect': 'Deny', 'Principal': '*', 'Condition': {'NotIpAddress': {'aws:SourceIp': '192.0.2.0/24'}}}
    assert policy_allows_everyone({'Statement': [UNSUPPORTED, outside]}) is False


def test_a_statement_without_any_principal_is_unknown_too():
    assert answers({**READ, 'Effect': 'Allow'}) == (None, None, 'unknown')


def test_the_findings_are_incomplete_and_not_clean():
    secret = {'policy_exposure': analyze_policy({'Statement': [UNSUPPORTED]}, 'present', OWN)[0]}
    assert classify_secret_policy_public(secret) == classify_secret_policy_cross_account(secret) == 'unknown'
    api = {'routes_status': 'complete', 'open_routes': ['GET /'], 'endpoint_types': ['REGIONAL'], 'stages_status': 'complete',
           'stages': {'a': {}}, 'policy_status': 'present', 'policy': {'Statement': [UNSUPPORTED]}}
    assert authorization_status(api) == 'unknown'
