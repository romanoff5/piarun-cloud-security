"""CloudWatch as its collector delivers it, from answers that a test describes by hand."""
import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

TOPIC = f'arn:aws:sns:{REGION}:{ACCOUNT}:alerts'
METRIC = [{'metricName': 'Seen', 'metricNamespace': 'Security', 'metricValue': '1'}]


def events(names, form='($.eventName = %s)'):
    return ' || '.join(form % name for name in names.split())


def of_service(name, names):
    return f'($.eventSource = {name}.amazonaws.com) && ({events(names)})'


# What the CIS AWS Foundations Benchmark asks for. The patterns of AWS are in test_aws_filter_patterns.py.
PATTERNS = {
    'unauthorized_api_calls': '($.errorCode = "*UnauthorizedOperation") || ($.errorCode = "AccessDenied*")',
    'console_login_mfa': '($.eventName = "ConsoleLogin") && ($.additionalEventData.MFAUsed != "Yes")',
    'root_usage': '$.userIdentity.type = "Root" && $.userIdentity.invokedBy NOT EXISTS && $.eventType != "AwsServiceEvent"',
    'iam_policy_changes': events(
        'DeleteGroupPolicy DeleteRolePolicy DeleteUserPolicy PutGroupPolicy PutRolePolicy PutUserPolicy CreatePolicy DeletePolicy '
        'CreatePolicyVersion DeletePolicyVersion AttachRolePolicy DetachRolePolicy AttachUserPolicy DetachUserPolicy '
        'AttachGroupPolicy DetachGroupPolicy', '($.eventName=%s)'),
    'cloudtrail_configuration_changes': events('CreateTrail UpdateTrail DeleteTrail StartLogging StopLogging'),
    'console_authentication_failures': '($.eventName = ConsoleLogin) && ($.errorMessage = "Failed authentication")',
    'cmk_deletion': of_service('kms', 'DisableKey ScheduleKeyDeletion'),
    's3_policy_changes': of_service('s3', 'PutBucketAcl PutBucketPolicy PutBucketCors PutBucketLifecycle PutBucketReplication '
                                    'DeleteBucketPolicy DeleteBucketReplication'),
    'aws_configuration_changes': of_service(
        'config', 'StopConfigurationRecorder DeleteDeliveryChannel PutDeliveryChannel PutConfigurationRecorder'),
    'security_group_changes': events(
        'AuthorizeSecurityGroupIngress AuthorizeSecurityGroupEgress RevokeSecurityGroupIngress RevokeSecurityGroupEgress '
        'CreateSecurityGroup DeleteSecurityGroup'),
    'nacl_changes': events('CreateNetworkAcl CreateNetworkAclEntry DeleteNetworkAcl DeleteNetworkAclEntry ReplaceNetworkAclEntry '
                           'ReplaceNetworkAclAssociation'),
    'network_gateways_changes': events('CreateCustomerGateway DeleteCustomerGateway AttachInternetGateway CreateInternetGateway '
                                       'DeleteInternetGateway DetachInternetGateway'),
    'route_table_changes': events('CreateRoute CreateRouteTable ReplaceRoute ReplaceRouteTableAssociation DeleteRouteTable DeleteRoute '
                                  'DisassociateRouteTable'),
    'vpc_changes': events(
        'CreateVpc DeleteVpc ModifyVpcAttribute AcceptVpcPeeringConnection CreateVpcPeeringConnection DeleteVpcPeeringConnection '
        'RejectVpcPeeringConnection AttachClassicLinkVpc DetachClassicLinkVpc DisableVpcClassicLink EnableVpcClassicLink')}


def alarm(name, **change):
    return {'AlarmName': name, 'AlarmArn': f'arn:aws:cloudwatch:{REGION}:{ACCOUNT}:alarm:{name}', 'ActionsEnabled': True,
            'AlarmActions': [TOPIC], 'MetricName': 'Seen', 'Namespace': 'Security', **change}


def metric_filter(name, pattern='', **change):
    return {'filterName': name, 'filterPattern': pattern, 'creationTime': 1, 'logGroupName': 'trail', 'metricTransformations': METRIC, **change}


def collect_region(alarms=(), filters=(), **answers):
    """(Region, gaps, account)"""
    service, gaps, account = collect('cloudwatch', {
        'cloudwatch:DescribeAlarms': {'MetricAlarms': list(alarms)}, 'logs:DescribeMetricFilters': {'metricFilters': list(filters)},
        **{name.replace('__', ':'): answer for name, answer in answers.items()}}, finalize=True)
    return service['regions'][REGION], gaps, account


def test_an_alarm_without_what_changes_all_the_time():
    changing = {'AlarmConfigurationUpdatedTimestamp': NOW, 'StateUpdatedTimestamp': NOW, 'StateReason': 'r', 'StateReasonData': '{}'}
    found, gaps, account = collect_region([alarm('one', **changing, StateValue='OK', Threshold=1.0), alarm('two')])
    arn = alarm('one')['AlarmArn']
    expected = {name: value for name, value in alarm('one').items() if name not in ('AlarmName', 'AlarmArn')}
    assert gaps == [] and account.messages == 0 and len(found['alarms']) == 2
    assert found['alarms'][get_non_provider_id(arn)] == {
        **expected, 'name': 'one', 'arn': arn, 'StateValue': 'OK', 'Threshold': 1.0, 'monitoring_action_status': 'enabled'}


@pytest.mark.parametrize('change, status', [
    ({'AlarmActions': []}, 'not_applicable'), ({'ActionsEnabled': False}, 'disabled'), ({}, 'enabled')])
def test_whether_an_alarm_does_anything(change, status):
    item, = collect_region([alarm('one', **change)])[0]['alarms'].values()
    assert item['monitoring_action_status'] == status


def test_a_metric_filter():
    found, gaps, _ = collect_region(filters=[metric_filter('seen', 'ERROR', applyOnTransformedLogs=False)])
    key = get_non_provider_id('seen1')
    assert gaps == [] and found['metric_filters'] == {key: {
        'id': key, 'name': 'seen', 'arn': f'arn:aws:cloudwatch:{REGION}::metric-filter/seen', 'pattern': 'ERROR', 'creation_time': 1,
        'metric_transformations': METRIC, 'log_group_name': 'trail'}}


@pytest.mark.parametrize('category', PATTERNS)
def test_patterns_that_watch_for_security_events(category):
    pattern = '{ ' + PATTERNS[category] + ' }'
    other = metric_filter('other', pattern.replace(' }', ' && $.a = 1 }'))
    found = collect_region([alarm('one')], [metric_filter('known', pattern), other])[0]
    assert found['metric_filters_pattern_checks'] == {name: name == category for name in PATTERNS}
    assert [item.get('security_pattern_categories') for item in found['metric_filters'].values()] == [[category], None]
    assert found['security_metric_alerting_status'] == 'review_required'


def test_a_region_without_filters_has_every_check_and_no_alerting():
    found, gaps, _ = collect_region()
    assert gaps == [] and found['metric_filters_pattern_checks'] == dict.fromkeys(PATTERNS, False)
    assert found['security_metric_alerting_status'] == 'missing'
    assert found['metric_filters_collection_status'] == found['metric_alarms_collection_status'] == 'complete'


@pytest.mark.parametrize('operation, status, reason', [
    ('cloudwatch__DescribeAlarms', 'metric_alarms_collection_status', 'describe_alarms'),
    ('logs__DescribeMetricFilters', 'metric_filters_collection_status', 'describe_metric_filters')])
def test_a_refused_list_does_not_look_like_an_empty_one(operation, status, reason):
    found, gaps, _ = collect_region([alarm('one')], [metric_filter('seen')], **{operation: denied()})
    assert found[status] == found['security_metric_alerting_status'] == 'unknown'
    unseen = None if status.startswith('metric_filters') else False
    assert found['metric_filters_pattern_checks'] == dict.fromkeys(PATTERNS, unseen)
    assert gaps == [('denied', 'cloudwatch', reason + 'AccessDenied', None), ('partial', 'cloudwatch', reason + 'Incomplete', None)]


@pytest.mark.parametrize('problem', [denied(), error('Throttling')], ids=['refused', 'throttled'])
def test_every_page_is_read_and_a_failed_one_keeps_those_before(problem):
    """X-64. A filter that nobody has seen can be on the page that failed."""
    known = '{ ' + PATTERNS['root_usage'] + ' }'
    pages = paged('metricFilters', ('nextToken', 'nextToken'), [metric_filter('one', known)], [metric_filter('two')])
    found, gaps, _ = collect_region(logs__DescribeMetricFilters=pages)
    assert gaps == [] and [item['name'] for item in found['metric_filters'].values()] == ['one', 'two']
    assert set(found['metric_filters_pattern_checks'].values()) == {True, False}
    found, gaps, _ = collect_region([alarm('one')], logs__DescribeMetricFilters=broken_later(pages, 'nextToken', problem))
    assert [item['name'] for item in found['metric_filters'].values()] == ['one'] and len(gaps) == 2
    assert found['metric_filters_collection_status'] == found['security_metric_alerting_status'] == 'unknown'
    assert found['metric_filters_pattern_checks'] == {name: True if name == 'root_usage' else None for name in PATTERNS}


@pytest.mark.parametrize('operation, kind, key, token', [
    ('cloudwatch__DescribeAlarms', 'alarms', 'MetricAlarms', 'NextToken'), ('logs__DescribeLogGroups', 'log_groups', 'logGroups', 'nextToken')])
def test_alarms_and_log_groups_keep_the_pages_before_a_failure(operation, kind, key, token):
    entries = [alarm('one')] if kind == 'alarms' else [{'logGroupName': 'one'}]
    pages = broken_later(paged(key, (token, token), entries, entries), token, error('Throttling'))
    found, gaps, account = collect_region(**{operation: pages})
    assert [item['name'] for item in found[kind].values()] == ['one'] and len(gaps) == 2 and account.messages == 1
