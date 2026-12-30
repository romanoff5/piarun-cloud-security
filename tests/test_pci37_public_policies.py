"""Ticket 37: the packaged rules for open policies of SES, SNS and SQS ask who a condition lets in, and not only for its keys."""

import pytest

from piarun.model import FindingStatus, Outcome
from tests.contract.declared import evaluate, inventory_of, paths, product_reader


REGION = 'us-east-1'
ACCOUNT = '111111111111'
RULES = (
    ('ses', 'identities', 'SendEmail'),
    ('sns', 'topics', 'Publish'),
    ('sqs', 'queues', 'SendMessage'),
)
CONDITIONS = (
    pytest.param({'ArnLike': {'aws:PrincipalArn': 'arn:aws:iam::*:role/sender'}}, Outcome.INSECURE, id='no-fixed-caller'),
    pytest.param({'ArnLike': {'aws:PrincipalArn': f'arn:aws:iam::{ACCOUNT}:role/*'}}, Outcome.SECURE, id='fixed-caller'),
    pytest.param({'ArnLike': {'aws:SourceArn': f'arn:aws:sns:*:{ACCOUNT}:*'}}, Outcome.SECURE, id='fixed-account-any-region'),
    pytest.param({'StringLike': {'aws:PrincipalArn': '*'}}, Outcome.INSECURE, id='only-a-wildcard'),
    pytest.param({'StringEquals': {'aws:CalledVia': 'cloudformation.amazonaws.com'}}, Outcome.INSECURE, id='names-no-caller'),
    # AWS shows this one for SES: docs.aws.amazon.com/ses/latest/dg/sending-authorization-policy-examples.html
    pytest.param({'StringEquals': {'aws:PrincipalOrgID': 'o-a1b2c3d4e5'}}, Outcome.SECURE, id='fixed-organization'),
    pytest.param({'StringEquals': {'aws:SourceVpce': 'vpce-1'}}, Outcome.SECURE, id='fixed-endpoint'),
    pytest.param({'Bool': {'aws:SecureTransport': 'true'}}, Outcome.INSECURE, id='tls-only'),
    pytest.param(None, Outcome.INSECURE, id='no-condition'),
    pytest.param({'IpAddress': {'aws:SourceIp': '198.51.100.0/24'}}, Outcome.SECURE, id='fixed-network'),
    pytest.param({'StringEquals': 'unreadable'}, Outcome.UNKNOWN, id='unreadable-condition'),
)


@pytest.fixture(params=RULES, ids=('ses', 'sns', 'sqs'))
def assessment(request):
    service, collection, action = request.param
    singular = {'ses': 'identity', 'sns': 'topic', 'sqs': 'queue'}[service]
    rule_file = f'{service}-{singular}-world-policy.json'
    rule_id = f'{service}-{singular}-world-{action}-policy'
    files, reader = product_reader('aws')
    rule_entries = files.read('rulesets/default.json')['rules'][rule_file]
    selected, = (entry for entry in rule_entries if entry.get('args') == [action])
    ruleset = reader.read({'rules': {rule_file: [selected]}}, 'ticket-37')
    assert ruleset.problems == ()
    return service, collection, action, rule_id, ruleset


def _inventory(assessment, condition, **changed):
    service, collection, action, _, _ = assessment
    statement = {'Effect': 'Allow', 'Principal': '*', 'Action': f'{service}:{action}', 'Condition': condition, **changed}
    policy = {'Statement': [statement]}
    resource = {'policies': {'example': policy}} if service == 'ses' else {'Policy': policy}
    tree = {service: {'regions': {REGION: {collection: {'candidate': resource}}}}}
    return inventory_of(tree)


@pytest.mark.parametrize(('condition', 'expected'), CONDITIONS)
def test_policy_statement_with_conditional_access(assessment, condition, expected):
    service, collection, _, rule_id, ruleset = assessment
    finding = evaluate(ruleset, _inventory(assessment, condition))[rule_id]
    suffix = '.policies.example.Statement.0' if service == 'ses' else '.Policy.Statement.0'
    assert paths(finding, expected) == [f'{service}.regions.{REGION}.{collection}.candidate{suffix}']
    assert finding.level.value == 'danger' and finding.numbers.checked == 1
    assert finding.numbers.flagged == int(expected is Outcome.INSECURE)
    assert finding.numbers.unknown == int(expected is Outcome.UNKNOWN)


@pytest.mark.parametrize(('changed', 'numbers'), [
    ({'Principal': None}, (0, 1)), ({'Principal': {'AWS': ACCOUNT}}, (0, 0)), ({'Effect': 'Deny'}, (0, 0)),
    ({'Action': 'ec2:RunInstances'}, (0, 0)), ({'Principal': {'AWS': [ACCOUNT, '*']}}, (1, 0))], ids=str)
def test_every_part_of_a_statement_counts(assessment, changed, numbers):
    finding = evaluate(assessment[-1], _inventory(assessment, {'ArnEquals': {}}, **changed))[assessment[-2]]
    assert (finding.numbers.flagged, finding.numbers.unknown) == numbers


def test_no_policy_statements_is_not_applicable(assessment):
    service, collection, _, rule_id, ruleset = assessment
    inventory = inventory_of({service: {'regions': {REGION: {collection: {}}}}})
    finding = evaluate(ruleset, inventory)[rule_id]
    assert finding.status is FindingStatus.NOT_APPLICABLE and finding.numbers.checked == 0
