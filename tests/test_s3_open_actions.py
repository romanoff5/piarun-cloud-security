"""X-96: a bucket policy statement for everyone is reported by one of two rules, however it names the actions."""
import pytest

from piarun.model import Outcome
from tests.contract.declared import evaluate, inventory_of, product_reader


FILES = ('s3-bucket-world-policy-star.json', 's3-bucket-world-policy-arg.json')
KINDS = {'Get', 'List', 'Put', 'Delete'}
CASES = (
    ({'Action': 's3:*'}, {'star'}),
    ({'Action': 'S3:*'}, {'star'}),
    ({'Action': '*'}, {'star'}),
    ({'Action': ['ec2:Describe*', 's3:*']}, {'star'}),
    ({'NotAction': 'iam:*'}, {'star'}),
    ({'NotAction': ['iam:*', 'sts:*']}, {'star'}),
    ({'Action': 's3:GetObject'}, {'Get'}),
    ({'Action': ['S3:getobject', 's3:PutObject']}, {'Get', 'Put'}),
    ({'NotAction': 's3:DeleteBucket'}, KINDS),
    ({'NotAction': 's3:Delete*'}, KINDS - {'Delete'}),
    ({'NotAction': 's3:*'}, set()),
    ({'Action': 'sns:Publish'}, set()),
)


@pytest.fixture(scope='module')
def ruleset():
    files, reader = product_reader('aws')
    rules = files.read('rulesets/default.json')['rules']
    found = reader.read({'rules': {name: rules[name] for name in FILES}}, 'x-96')
    assert found.problems == () and len(found.rules) == 1 + len(KINDS)
    return found


def outcomes(ruleset, **statement):
    """{'star' or the kind of actions: what the rule says about the one statement}"""
    policy = {'Statement': [{'Effect': 'Allow', 'Principal': '*', 'Resource': 'arn:aws:s3:::one/*', **statement}]}
    bucket = {'id': 'one', 'name': 'one', 'policy_collection_status': 'success', 'policy': policy}
    findings = evaluate(ruleset, inventory_of({'s3': {'buckets': {'one': bucket}, 'buckets_count': 1}}))
    assert {finding.numbers.checked for finding in findings.values()} == {1}
    short = {name: name.removeprefix('s3-bucket-world-').removesuffix('-policy').removeprefix('policy-') for name in findings}
    return {short[name]: finding.items[0].outcome for name, finding in findings.items()}


@pytest.mark.parametrize(('actions', 'reported'), CASES, ids=[str(actions) for actions, _ in CASES])
def test_an_open_statement_is_reported_once_for_what_it_allows(ruleset, actions, reported):
    found = outcomes(ruleset, **actions)
    assert {name for name, outcome in found.items() if outcome is Outcome.INSECURE} == reported
    assert Outcome.UNKNOWN not in found.values()


@pytest.mark.parametrize('changed', [
    {'Effect': 'Deny'}, {'Principal': {'AWS': 'arn:aws:iam::111111111111:root'}},
    {'Condition': {'StringEquals': {'aws:SourceVpce': 'vpce-1'}}}], ids=str)
@pytest.mark.parametrize('actions', [{'Action': 'S3:*'}, {'NotAction': 'iam:*'}], ids=str)
def test_a_statement_that_is_not_for_everyone_is_no_finding(ruleset, actions, changed):
    assert set(outcomes(ruleset, **actions, **changed).values()) == {Outcome.SECURE}


def test_a_statement_without_actions_is_unknown(ruleset):
    assert set(outcomes(ruleset).values()) == {Outcome.UNKNOWN}
