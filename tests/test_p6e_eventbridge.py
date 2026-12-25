"""EventBridge: collection of buses, rules and targets, normalisation, and rules on collected buses."""
import json

import pytest

from ScoutSuite.providers.aws.facade.eventbridge import EventBridgeFacade
from ScoutSuite.providers.aws.resources.eventbridge.buses import Buses
from tests.aws_collect import (
    ACCOUNT, REGION, check_partial, check_rule, check_unknown, collect, denied, gaps, only, regional)

OTHER, PREFIX = '222222222222', f'arn:aws:events:{REGION}:'


def buses(*statements, target=ACCOUNT, state='ENABLED', **answers):
    policy = {'Policy': json.dumps({'Statement': [
        {'Effect': 'Allow', 'Action': 'events:PutEvents', 'Resource': '*', **row} for row in statements]})} if statements else {}

    def page(parameters):
        """The bus is on the second page. This list has no SDK paginator."""
        if not parameters.get('NextToken'):
            return {'EventBuses': [], 'NextToken': 'next'}
        return {'EventBuses': [{'Name': 'aws.partner/demo', 'Arn': f'{PREFIX}{ACCOUNT}:event-bus/aws.partner/demo', **policy}]}
    return collect('eventbridge', EventBridgeFacade, {'buses': Buses}, {
        'ListEventBuses': page,
        'ListRules': {'Rules': [{'Name': 'all', 'Arn': f'{PREFIX}{ACCOUNT}:rule/demo/all', 'State': state, 'EventPattern': '{}'}]},
        'ListTargetsByRule': {'Targets': [
            {'Id': '1', 'Arn': f'{PREFIX}{target}:event-bus/default', 'Input': '{"password": "DO_NOT_LEAK_VALUE_123"}',
             'HttpParameters': {'HeaderParameters': {'X-Key': 'DO_NOT_LEAK_VALUE_123'}},
             'DeadLetterConfig': {'Arn': 'arn:queue'}}]},
        **answers})


EVERYONE, NAMED = {'Principal': '*'}, {'Principal': {'AWS': f'arn:aws:iam::{OTHER}:root'}}
IN_ORGANIZATION = {**EVERYONE, 'Condition': {'StringEquals': {'aws:PrincipalOrgID': 'o-1'}}}
OWN = {'Principal': {'AWS': ACCOUNT}}
CASES = {
    'eventbridge-bus-open-to-everyone': (
        buses(EVERYONE)[0], [buses()[0], buses(IN_ORGANIZATION)[0], buses(NAMED)[0], buses(OWN)[0]], 1),
    'eventbridge-bus-cross-account-access': (buses(NAMED)[0], [buses()[0], buses(OWN)[0]], 1),
    'eventbridge-rule-sends-to-another-account': (
        buses(target=OTHER)[0], [buses()[0], buses(target=OTHER, state='DISABLED')[0]], 1),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rules(rule, tmp_path):
    check_rule(rule, CASES[rule], {'eventbridge': regional(buses={})}, tmp_path)


@pytest.mark.parametrize('operation', ['ListEventBuses', 'ListRules', 'ListTargetsByRule'])
def test_a_denied_read_is_a_gap(operation, tmp_path):
    services, issues = buses(**{operation: denied()})
    assert gaps(issues) == {('eventbridge', 'denied', REGION)}
    if operation == 'ListRules':
        assert only(services, 'eventbridge', 'buses')['rules_status'] == 'failed'
    if operation == 'ListTargetsByRule':
        check_unknown('eventbridge-rule-sends-to-another-account', services, tmp_path)


def test_an_unreadable_policy_is_unknown(tmp_path):
    services, _ = buses({'Principal': {'AWS': 'AIDAEXAMPLE'}})
    check_unknown('eventbridge-bus-open-to-everyone', services, tmp_path)


def test_a_repeated_page_token_ends_with_a_gap():
    services, issues = buses(ListEventBuses={'EventBuses': [], 'NextToken': 'same'})
    assert services['eventbridge']['regions'][REGION]['buses'] == {} and gaps(issues) == {('eventbridge', 'failed', REGION)}


def test_target_input_is_not_kept():
    services, issues = buses(NAMED)
    assert not issues and 'DO_NOT_LEAK' not in json.dumps(services)
    bus, rule = only(services, 'eventbridge', 'buses'), only(services, 'eventbridge', 'buses', 'rules')
    assert bus['policy_external_principals'] == [f'arn:aws:iam::{OTHER}:root'] and bus['name'] == 'aws.partner/demo'
    assert rule['targets'][0]['dead_letter_queue_arn'] == 'arn:queue' and rule['event_pattern'] == '{}'


def test_partial():
    check_partial('eventbridge', 'buses', 'buse')
