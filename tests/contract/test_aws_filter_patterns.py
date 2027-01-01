"""X-86: the filter patterns that AWS publishes count as watching the event, however they are spaced.

Read on 2026-12-30 in https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html, CloudWatch.1 to .14.
"""
import pytest

from piarun.providers.aws.resources.cloudwatch.filter_patterns import add_security_categories
from piarun.providers.aws.resources.cloudwatch.security_alerting import assess_security_metric_alerting
from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.contract.joined_services import join, REGION
from tests.contract.network_collection import collect
from tests.contract.test_aws_cloudwatch import alarm, metric_filter
from tests.contract.test_aws_watched_events import trail, trails


def one_of(names):
    return ' || '.join(f'($.eventName={name})' for name in names.split())


def events(names, service=None):
    return f'{{($.eventSource={service}.amazonaws.com) && ({one_of(names)})}}' if service else f'{{{one_of(names)}}}'


ROOT = '{$.userIdentity.type="Root" && $.userIdentity.invokedBy NOT EXISTS && $.eventType !="AwsServiceEvent"}'
IAM = ('DeleteGroupPolicy DeleteRolePolicy DeleteUserPolicy PutGroupPolicy PutRolePolicy PutUserPolicy '
       'CreatePolicy DeletePolicy CreatePolicyVersion DeletePolicyVersion AttachRolePolicy DetachRolePolicy '
       'AttachUserPolicy DetachUserPolicy AttachGroupPolicy DetachGroupPolicy')
S3 = ('PutBucketAcl PutBucketPolicy PutBucketCors PutBucketLifecycle PutBucketReplication DeleteBucketPolicy DeleteBucketCors '
      'DeleteBucketLifecycle DeleteBucketReplication')
GROUPS = ('AuthorizeSecurityGroupIngress AuthorizeSecurityGroupEgress RevokeSecurityGroupIngress RevokeSecurityGroupEgress '
          'CreateSecurityGroup DeleteSecurityGroup')
AWS = {
    'root_usage': ROOT,
    'unauthorized_api_calls': '{($.errorCode="*UnauthorizedOperation") || ($.errorCode="AccessDenied*")}',
    'console_login_mfa': ('{ ($.eventName = "ConsoleLogin") && ($.additionalEventData.MFAUsed != "Yes") && '
                          '($.userIdentity.type = "IAMUser") && ($.responseElements.ConsoleLogin = "Success") }'),
    'iam_policy_changes': events(IAM, 'iam'),
    'cloudtrail_configuration_changes': events('CreateTrail UpdateTrail DeleteTrail StartLogging StopLogging'),
    'console_authentication_failures': '{($.eventName=ConsoleLogin) && ($.errorMessage="Failed authentication")}',
    'cmk_deletion': events('DisableKey ScheduleKeyDeletion', 'kms'),
    's3_policy_changes': events(S3, 's3'),
    'aws_configuration_changes': events(
        'StopConfigurationRecorder DeleteDeliveryChannel PutDeliveryChannel PutConfigurationRecorder', 'config'),
    'security_group_changes': events(GROUPS),
    'nacl_changes': events('CreateNetworkAcl CreateNetworkAclEntry DeleteNetworkAcl DeleteNetworkAclEntry '
                           'ReplaceNetworkAclEntry ReplaceNetworkAclAssociation'),
    'network_gateways_changes': events('CreateCustomerGateway DeleteCustomerGateway AttachInternetGateway '
                                       'CreateInternetGateway DeleteInternetGateway DetachInternetGateway'),
    'route_table_changes': events('CreateRoute CreateRouteTable ReplaceRoute ReplaceRouteTableAssociation DeleteRouteTable '
                                  'DeleteRoute DisassociateRouteTable', 'ec2'),
    'vpc_changes': events('CreateVpc DeleteVpc ModifyVpcAttribute AcceptVpcPeeringConnection CreateVpcPeeringConnection '
                          'DeleteVpcPeeringConnection RejectVpcPeeringConnection AttachClassicLinkVpc DetachClassicLinkVpc '
                          'DisableVpcClassicLink EnableVpcClassicLink'),
}


def watched(pattern):
    return {name for name, seen in add_security_categories([{'pattern': pattern}], complete=True).items() if seen}


@pytest.mark.parametrize('category', AWS)
def test_each_pattern_of_aws_is_recognised_for_its_event_only(category):
    assert watched(AWS[category]) == {category}
    assert len(add_security_categories([], complete=True)) == len(AWS) == 14


@pytest.mark.parametrize('pattern', [
    # https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudwatch-alarms-for-cloudtrail.html, without any spaces
    '{' + one_of(IAM).replace(' ', '') + '}', AWS['iam_policy_changes'].replace('=', ' =\n  ').replace('||', '||\t')])
def test_spaces_between_the_parts_mean_nothing(pattern):
    assert watched(pattern) == {'iam_policy_changes'}


@pytest.mark.parametrize('pattern', [
    AWS['console_authentication_failures'].replace('Failed authentication', 'Failedauthentication'),
    AWS['console_authentication_failures'].replace('"Failed', '" Failed'),
    ROOT.replace('NOT EXISTS', 'NOTEXISTS'), ROOT.replace('&&', '||'), ROOT.replace('!=', '='), ROOT.replace('Root', 'root'),
    ROOT.replace('"}', '" && $.awsRegion = "eu-west-1"}'), events(GROUPS.replace(' DeleteSecurityGroup', '')),
    ROOT[1:-1], '', '"'],
    ids=['no space in a value', 'more space in a value', 'joined words', 'other operator', 'other comparison', 'other case',
         'one more term', 'one event less', 'no braces', 'nothing', 'open quote'])
def test_a_pattern_that_can_mean_something_else_does_not_count(pattern):
    assert watched(pattern) == set()


@pytest.mark.parametrize(('metric', 'status'), [('seen', 'review_required'), ('other', 'unlinked_security_filters')])
def test_an_alarm_can_be_matched_to_a_filter_with_the_pattern_of_aws(metric, status):
    """The rule of the default ruleset called such a filter unrecognized, whatever the alarm was."""
    found = {'pattern': ROOT, 'metric_transformations': [{'metricNamespace': 'LogMetrics', 'metricName': 'seen'}]}
    add_security_categories([found], complete=True)
    alarm = {'ActionsEnabled': True, 'AlarmActions': ['arn:aws:sns:eu-west-1:111111111111:t'],
             'Namespace': 'LogMetrics', 'MetricName': metric}
    assert assess_security_metric_alerting({'f': found}, {'a': alarm}) == status


RULES = {category: 'logs-no-alarm-' + category.replace('_', '-') for category in AWS} | {
    'console_login_mfa': 'logs-no-alarm-signin-without-mfa'}


@pytest.mark.parametrize('category', AWS)
def test_the_filter_of_aws_answers_the_rule_for_its_event_only(category):
    """With a trail that sends every event to the log group of the filter, and an alarm for its metric."""
    found, gaps, _ = collect('cloudwatch', {
        'cloudwatch:DescribeAlarms': {'MetricAlarms': [alarm('one')]}, 'logs:DescribeLogGroups': {'logGroups': []},
        'logs:DescribeMetricFilters': {'metricFilters': [metric_filter('one', AWS[category])]}}, finalize=True)
    rules = product_reader('aws')[1].read(
        {'rules': {f'{name}.json': [{'enabled': True, 'level': 'warning'}] for name in RULES.values()}}, 'the 14 rules')
    services = join({'cloudwatch': found, 'cloudtrail': {'regions': {REGION: trails(trail())}}})
    outcomes = evaluate(rules, inventory_of(services))
    assert gaps == [] and {name: outcome.status.value for name, outcome in outcomes.items()} == {
        name: 'secure' if name == RULES[category] else 'flagged' for name in RULES.values()}
