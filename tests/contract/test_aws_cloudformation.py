"""CloudFormation stacks as their collector delivers them, from answers that a test describes by hand."""
import json

import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

ARN = f'arn:aws:cloudformation:{REGION}:{ACCOUNT}:stack/'
ROLE = f'arn:aws:iam::{ACCOUNT}:role/deploy'
TOPIC = f'arn:aws:sns:{REGION}:{ACCOUNT}:changes'
POLICY = {'Statement': [{'Effect': 'Allow', 'Action': 'Update:*', 'Principal': '*', 'Resource': '*'}]}


def summary(name, drift='IN_SYNC', **change):
    return {'StackId': ARN + name, 'StackName': name, 'CreationTime': NOW, 'StackStatus': 'CREATE_COMPLETE',
            'DriftInformation': {'StackDriftStatus': drift}, **change}


def template(**policies):
    """A template in JSON with one bucket for each name. None: the bucket has no policy."""
    return json.dumps({'AWSTemplateFormatVersion': '2010-09-09', 'Resources': {
        name: {'Type': 'AWS::S3::Bucket', **({'DeletionPolicy': policy} if policy else {})} for name, policy in policies.items()}})


def collect_stacks(*summaries, described=None, **answers):
    """(stacks by name, gaps, account). described: what DescribeStacks adds to every summary."""
    names = {entry['StackName']: entry for entry in summaries}
    every = {'ListStacks': {'StackSummaries': list(summaries)}, 'GetTemplate': {'TemplateBody': template(data='Retain')},
             'DescribeStacks': lambda request: {'Stacks': [{**names[request['StackName']], **(described or {})}]}, **answers}
    service, gaps, account = collect('cloudformation', {'cloudformation:' + name: answer for name, answer in every.items()})
    found = service['regions'][REGION]['stacks']
    assert all(key == get_non_provider_id(stack['name']) for key, stack in found.items())
    return {stack['name']: stack for stack in found.values()}, gaps, account


def test_a_stack_with_everything():
    found, gaps, account = collect_stacks(
        summary('app', 'DRIFTED', ParentId='parent'), summary('gone', StackStatus='DELETE_COMPLETE'),
        described={'RoleARN': ROLE, 'EnableTerminationProtection': True, 'NotificationARNs': [TOPIC], 'Tags': []},
        GetStackPolicy={'StackPolicyBody': json.dumps(POLICY)})
    assert gaps == [] and account.messages == 0
    assert found == {'app': {
        'id': ARN + 'app', 'arn': ARN + 'app', 'name': 'app', 'CreationTime': NOW, 'StackStatus': 'CREATE_COMPLETE', 'ParentId': 'parent',
        'drifted': True, 'termination_protection': True, 'EnableTerminationProtection': True, 'RoleARN': ROLE, 'Tags': [],
        'NotificationARNs': [TOPIC], 'notificationARNs': [TOPIC], 'policy': POLICY, 'deletion_policy': True,
        'description_collection_status': 'complete'}}
    assert account.requests['cloudformation:GetTemplate'] == account.requests['cloudformation:GetStackPolicy'] == 1


def test_what_a_simple_stack_does_not_have():
    found, gaps, _ = collect_stacks(summary('app'))
    assert gaps == [] and 'policy' not in found['app']
    assert found['app']['drifted'] is found['app']['termination_protection'] is False and found['app']['notificationARNs'] == []


LOOP = json.dumps({'Transform': 'AWS::LanguageExtensions', 'Resources': {
    'Fn::ForEach::Topics': ['Name', ['a', 'b'], {'Topic${Name}': {'Type': 'AWS::SNS::Topic', 'DeletionPolicy': 'Retain'}}]}})


@pytest.mark.parametrize('body, expected', [
    (LOOP, None),  # What a loop makes is not judged.
    ('{}', None), (template(a={'Ref': 'Keep'}), None),
    ('{"Resources": {"Fn::Transform": {"Name": "AWS::Include"}}}', None),
    (template(a=None, b={'Ref': 'Keep'}), False),
    (template(a='Retain', b='Snapshot'), True), (template(a='Retain', b='Delete'), False), (template(a='Retain', b=None), False),
    (template(), True), ('Resources:\n  a:\n    Type: AWS::S3::Bucket\n', None)])
def test_whether_deleting_the_stack_keeps_its_resources(body, expected):
    found, gaps, _ = collect_stacks(summary('app'), GetTemplate={'TemplateBody': body})
    assert gaps == [] and found['app']['deletion_policy'] is expected and 'template' not in found['app']


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('StackSummaries', ('NextToken', 'NextToken'), [summary('one')], [summary('two')])
    described = {'DescribeStacks': lambda request: {'Stacks': [summary(request['StackName'])]}}
    found, gaps, _ = collect_stacks(ListStacks=pages, **described)
    assert gaps == [] and list(found) == ['one', 'two']
    for problem, gap in ((denied(), ('denied', 'cloudformation', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'cloudformation', 'ListStacksThrottling', REGION))):
        found, gaps, _ = collect_stacks(ListStacks=broken_later(pages, 'NextToken', problem), **described)
        assert list(found) == ['one'] and gaps == [gap]


@pytest.mark.parametrize('operation, gaps_left', [
    ('DescribeStacks', [('denied', 'cloudformation', 'DescribeStacksAccessDenied', REGION)]), ('GetTemplate', []), ('GetStackPolicy', [])])
def test_a_refused_detail_keeps_the_stack(operation, gaps_left):
    """Without a gap there is a message, of which the scan makes one."""
    found, gaps, account = collect_stacks(summary('app'), summary('web'), **{operation: denied()})
    assert list(found) == ['app', 'web'] and gaps[:1] == gaps_left and account.messages >= 2
    assert found['app']['description_collection_status'] == ('failed' if operation == 'DescribeStacks' else 'complete')
    assert found['app']['arn'] == ARN + 'app' and found['app']['StackStatus'] == 'CREATE_COMPLETE'
    assert found['app']['deletion_policy'] is (None if operation == 'GetTemplate' else True)
    unread = (None, None) if operation == 'DescribeStacks' else (False, [])  # X-67
    assert (found['app']['termination_protection'], found['app']['notificationARNs']) == unread


def test_what_aws_leaves_out_is_unknown_and_costs_no_other_stack():
    """X-62"""
    bare = {name: value for name, value in summary('bare').items() if name not in ('StackId', 'DriftInformation')}
    found, gaps, account = collect_stacks(bare, summary('odd', DriftInformation={'StackDriftStatus': 'NOT_CHECKED'}), summary('web'))
    assert list(found) == ['bare', 'odd', 'web'] and gaps == [] and account.messages == 0
    assert found['bare']['drifted'] is found['bare']['id'] is found['bare']['arn'] is None
    assert found['odd']['drifted'] is found['web']['drifted'] is False


def test_a_template_that_is_not_ready_is_no_failure():
    problem = error('ValidationError')
    problem.response['Error']['Message'] = 'Template is not ready'
    problem.args = ('Template is not ready',)
    found, gaps, account = collect_stacks(summary('app'), GetTemplate=problem)
    assert list(found) == ['app'] and gaps == [] and account.messages == 0


def test_a_failure_of_the_first_page_is_a_gap():
    found, gaps, account = collect_stacks(ListStacks=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'cloudformation', 'ListStacksInternalFailure', REGION)] and account.messages == 1
