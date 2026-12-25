"""Step Functions: collection without definitions, normalisation, and rules on collected state machines."""
import json

import pytest

from ScoutSuite.providers.aws.facade.stepfunctions import StepFunctionsFacade
from ScoutSuite.providers.aws.resources.stepfunctions.state_machines import StateMachines
from tests.aws_collect import (
    ACCOUNT, REGION, check_partial, check_rule, check_unknown, collect, denied, gaps, only, regional)

ARN = f'arn:aws:states:{REGION}:{ACCOUNT}:stateMachine:'


def machines(*names, describe=None, **logging):
    rows = [{'stateMachineArn': ARN + name, 'name': name, 'type': 'STANDARD', 'creationDate': 0} for name in names or ['demo']]

    def page(parameters):
        """One state machine on each page."""
        position = int(parameters.get('nextToken') or 0)
        more = {'nextToken': str(position + 1)} if position + 1 < len(rows) else {}
        return {'stateMachines': rows[position:position + 1], **more}

    def details(parameters):
        assert parameters['includedData'] == 'METADATA_ONLY'
        return {'stateMachineArn': parameters['stateMachineArn'], 'name': 'demo', 'status': 'ACTIVE', 'type': 'STANDARD',
                'definition': 'DO_NOT_LEAK_VALUE_123', 'roleArn': 'arn:role', 'creationDate': 0,
                'loggingConfiguration': {'level': 'OFF', 'includeExecutionData': False, **logging}}
    return collect('stepfunctions', StepFunctionsFacade, {'state_machines': StateMachines}, {
        'ListStateMachines': page, 'DescribeStateMachine': describe or details})


CASES = {
    'stepfunctions-state-machine-logging-disabled': (machines()[0], [machines(level='ERROR')[0]], 1),
    'stepfunctions-state-machine-logs-execution-data': (
        machines(level='ALL', includeExecutionData=True)[0],
        [machines(level='ALL')[0], machines(includeExecutionData=True)[0]], 1),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rules(rule, tmp_path):
    check_rule(rule, CASES[rule], {'stepfunctions': regional(state_machines={})}, tmp_path)
    services, issues = machines(describe=denied())
    assert gaps(issues) == {('stepfunctions', 'denied', REGION)}
    check_unknown(rule, services, tmp_path)


def test_every_page_is_read_and_no_definition_is_kept():
    services, issues = machines('one', 'two', 'three')
    found = services['stepfunctions']['regions'][REGION]['state_machines'].values()
    assert sorted(row['arn'] for row in found) == [ARN + name for name in ('one', 'three', 'two')] and not issues
    assert 'DO_NOT_LEAK' not in json.dumps(services)


def test_log_destination_and_role_are_kept():
    item = only(machines(level='ALL', destinations=[{'cloudWatchLogsLogGroup': {'logGroupArn': 'arn:logs'}}])[0],
                'stepfunctions', 'state_machines')
    assert (item['log_destinations'], item['role_arn'], item['log_level']) == (['arn:logs'], 'arn:role', 'ALL')


def test_partial():
    check_partial('stepfunctions', 'state_machines', 'state_machine')
