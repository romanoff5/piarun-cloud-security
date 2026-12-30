"""Two metric filters of different log groups are two resources, also with the same name and time (X-65)."""
from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import REGION
from tests.contract.network_collection import collect

ROOT = '{ $.userIdentity.type = "Root" && $.userIdentity.invokedBy NOT EXISTS && $.eventType != "AwsServiceEvent" }'
FIRST_CHOICE = get_non_provider_id('same1')  # The ID of a filter in reports from before.


def metric_filter(log_group, name='same', time=1, pattern=''):
    return {'filterName': name, 'creationTime': time, 'logGroupName': log_group, 'filterPattern': pattern,
            'metricTransformations': [{'metricName': 'm', 'metricNamespace': 'n', 'metricValue': '1'}]}


def collected(*filters):
    """({ID: log group}, whether a filter watches the root user)"""
    found, gaps, _ = collect('cloudwatch', {
        'cloudwatch:DescribeAlarms': {'MetricAlarms': []}, 'logs:DescribeMetricFilters': {'metricFilters': list(filters)},
        'logs:DescribeLogGroups': {'logGroups': []}}, finalize=True)
    region = found['regions'][REGION]
    assert gaps == [] and region['metric_filters_count'] == len(region['metric_filters'])
    assert all(key == item['id'] for key, item in region['metric_filters'].items())
    return ({key: item['log_group_name'] for key, item in region['metric_filters'].items()},
            region['metric_filters_pattern_checks']['root_usage'])


def test_filters_of_two_log_groups_do_not_hide_each_other():
    """The first one was lost, and with it the check that it serves."""
    found, watched = collected(metric_filter('trail', pattern=ROOT), metric_filter('app'), metric_filter('audit'))
    assert sorted(found.values()) == ['app', 'audit', 'trail'] and watched


def test_the_filter_that_earlier_reports_show_keeps_its_id():
    """That was the last one of the list, so a saved exception means the same filter."""
    assert collected(metric_filter('trail'), metric_filter('app'))[0][FIRST_CHOICE] == 'app'
    assert collected(metric_filter('trail'))[0] == {FIRST_CHOICE: 'trail'}


def test_ids_are_the_same_in_every_scan():
    filters = [metric_filter('trail'), metric_filter('app'), metric_filter('trail', time=2), metric_filter('trail', 'other')]
    assert collected(*filters) == collected(*filters)
    assert collected(*filters)[0][get_non_provider_id('same1trail')] == 'trail'


def test_a_filter_that_is_listed_twice_is_one():
    assert collected(metric_filter('trail'), metric_filter('trail'))[0] == {FIRST_CHOICE: 'trail'}
