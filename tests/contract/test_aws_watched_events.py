"""Whether an alarm follows a security event: the trail, its log group, the metric filter, the alarm and its action (X-85).

https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html, "The check results in FAILED findings"
"""
import pytest

from tests.contract.adapter_current import ACCOUNT
from tests.contract.joined_services import FAR, join, REGION

OTHER = '222222222222'
WRITES = {'EventSelectors': [{'ReadWriteType': 'WriteOnly', 'IncludeManagementEvents': True}]}
EVERYTHING = {'EventSelectors': [{'ReadWriteType': 'All', 'IncludeManagementEvents': True}]}


def arn(service, name, region=REGION, account=ACCOUNT):
    return f'arn:aws:{service}:{region}:{account}:{name}'


def trail(**change):
    return {'name': 'main', 'TrailARN': arn('cloudtrail', 'trail/main'), 'HomeRegion': REGION, 'IsMultiRegionTrail': True,
            'IsLogging': True, 'ManagementEventsEnabled': True, 'IncludeGlobalServiceEvents': True, **EVERYTHING,
            'CloudWatchLogsLogGroupArn': arn('logs', 'log-group:trail:*'), **change}


def metric_filter(**change):
    return {'name': 'root', 'log_group_name': 'trail', 'security_pattern_categories': ['root_usage', 'cmk_deletion'],
            'metric_transformations': [{'metricNamespace': 'Security', 'metricName': 'Root'}], **change}


def alarm(**change):
    return {'name': 'root', 'Namespace': 'Security', 'MetricName': 'Root', 'monitoring_action_status': 'enabled', **change}


def region(filters=(), alarms=(), **change):
    return {'metric_filters': dict(enumerate(filters)), 'alarms': dict(enumerate(alarms)), 'log_groups': {},
            'metric_filters_collection_status': 'complete', 'metric_alarms_collection_status': 'complete', **change}


def trails(*found, **change):
    return {'trails': {one['name']: one for one in found}, 'trails_inventory_status': 'complete', **change}


FULL = region([metric_filter()], [alarm()])


def watched(home=FULL, trail_regions=None, event='root_usage', **more):
    """(status, answer, reasons) of an event in an account with a trail in one Region and nothing in the other."""
    trail_regions = {REGION: trails(trail()), FAR: trails()} if trail_regions is None else trail_regions
    services = join({'cloudwatch': {'regions': {REGION: home, FAR: region(), **more}}, 'cloudtrail': {'regions': trail_regions}})
    entry = services['cloudwatch']['watched_events'][event]
    return entry['alarm_status'], entry['watched'], [chain['reason'] for chain in entry['chains'] if chain['reason']]


def with_trail(**change):
    return watched(trail_regions={REGION: trails(trail(**change))})


def test_an_event_with_the_whole_chain_is_watched_although_other_regions_have_nothing():
    assert watched() == ('configured', True, [])
    assert watched(event='vpc_changes') == ('no_filter', False, [])


@pytest.mark.parametrize('home, status', [
    (region(), 'no_filter'), (region([], [alarm()]), 'no_filter'),
    (region([metric_filter(log_group_name='other')], [alarm()]), 'no_filter'),
    (region([metric_filter(security_pattern_categories=[])], [alarm()]), 'no_filter'),
    (region([metric_filter()]), 'no_alarm'), (region([metric_filter()], [alarm(MetricName='Other')]), 'no_alarm'),
    (region([metric_filter()], [alarm(Dimensions=[{'Name': 'User', 'Value': 'a'}])]), 'no_alarm'),
    (region([metric_filter()], [alarm(monitoring_action_status='disabled')]), 'no_action'),
    (region([metric_filter()], [alarm(monitoring_action_status='not_applicable')]), 'no_action')])
def test_each_missing_link_is_named(home, status):
    assert watched(home) == (status, False, [])


def test_an_alarm_in_another_region_does_not_see_the_metric():
    assert watched(region([metric_filter()]), **{FAR: region([], [alarm()])}) == ('no_alarm', False, [])


@pytest.mark.parametrize('home, reason', [
    (region(metric_filters_collection_status='unknown'), 'filters_not_all_read'),
    (region([metric_filter()], metric_alarms_collection_status='unknown'), 'alarms_not_all_read'),
    (region([metric_filter()], [alarm(monitoring_action_status='unknown')]), 'alarm_needs_review'),
    (region([metric_filter()], [alarm(Metrics=[{'MetricStat': {'Metric': {'Namespace': 'Security', 'MetricName': 'Root'}}}])]),
     'alarm_needs_review'),
    (region([metric_filter()], [alarm(Metrics=[{'Expression': 'SELECT SUM(Root) FROM Security'}])]), 'alarm_needs_review')])
def test_what_was_not_read_is_unknown(home, reason):
    assert watched(home) == ('unknown', None, [reason])


def test_an_alarm_for_one_value_of_a_dimension_is_not_enough():
    """Each value is a metric of its own, so this alarm hears of one call only, such as DisableKey."""
    split = metric_filter(metric_transformations=[
        {'metricNamespace': 'Security', 'metricName': 'Root', 'dimensions': {'EventName': '$.eventName'}}])
    one = alarm(Dimensions=[{'Name': 'EventName', 'Value': 'DisableKey'}])
    assert watched(region([split], [one]), event='cmk_deletion') == ('unknown', None, ['alarm_needs_review'])
    assert watched(region([split], [alarm()]), event='cmk_deletion') == ('no_alarm', False, [])
    silent = {**one, 'monitoring_action_status': 'disabled'}
    assert watched(region([split], [silent]), event='cmk_deletion') == ('no_action', False, [])


def test_a_refused_list_does_not_spoil_a_chain_that_was_seen():
    home = {**FULL, 'metric_filters_collection_status': 'unknown', 'metric_alarms_collection_status': 'unknown'}
    assert watched(home) == ('configured', True, [])


def test_an_expression_about_another_metric_is_no_alarm_for_the_event():
    other = alarm(Metrics=[{'Expression': 'SUM(METRICS())'}, {'MetricStat': {'Metric': {'Namespace': 'AWS/EC2', 'MetricName': 'CPU'}}}])
    assert watched(region([metric_filter()], [other])) == ('no_alarm', False, [])


@pytest.mark.parametrize('change, expected', [
    ({'IsLogging': False}, ('no_trail', False, [])), ({'CloudWatchLogsLogGroupArn': None}, ('no_log_group', False, [])),
    ({'ManagementEventsEnabled': False, 'EventSelectors': []}, ('no_trail', False, [])),
    ({'IsLogging': None}, ('unknown', None, ['trail_status_unknown'])),
    ({'ManagementEventsEnabled': None}, ('unknown', None, ['recorded_events_unknown_or_partial'])),
    (WRITES, ('unknown', None, ['recorded_events_unknown_or_partial'])),
    ({'LatestCloudWatchLogsDeliveryError': 'AccessDenied'}, ('unknown', None, ['delivery_to_log_group_failed'])),
    ({'IsMultiRegionTrail': False}, ('unknown', None, ['trail_of_one_region'])),
    ({'CloudWatchLogsLogGroupArn': arn('logs', 'log-group:trail:*', region='ap-south-1')}, ('unknown', None, ['region_not_scanned'])),
    ({'CloudWatchLogsLogGroupArn': arn('logs', 'log-group:trail:*', account=OTHER)},
     ('unknown', None, ['log_group_of_another_account'])),
    ({'TrailARN': arn('cloudtrail', 'trail/main', account=OTHER), 'CloudWatchLogsLogGroupArn': None},
     ('unknown', None, ['trail_of_another_account']))], ids=str)
def test_the_trail_decides_what_can_be_said(change, expected):
    assert with_trail(**change) == expected


def test_no_trail_is_no_alarm_and_a_refused_list_is_unknown():
    assert watched(trail_regions={REGION: trails(), FAR: trails()}) == ('no_trail', False, [])
    refused = trails(trails_inventory_status='failed')
    assert watched(trail_regions={REGION: trails(), FAR: refused}) == ('unknown', None, [])
    assert watched(trail_regions={REGION: trails(trail()), FAR: refused}) == ('configured', True, [])


def test_a_trail_whose_region_was_not_scanned_is_unknown():
    link = {'name': 'main', 'HomeRegion': 'ap-south-1', 'scout_link': 'services.cloudtrail.regions.ap-south-1.trails.main'}
    assert watched(trail_regions={REGION: trails(link)}) == ('unknown', None, [])


def test_the_best_of_two_trails_counts():
    silent = trail(name='second', CloudWatchLogsLogGroupArn=None)
    assert watched(trail_regions={REGION: trails(silent, trail())}) == ('configured', True, [])


def test_changes_need_only_a_trail_that_records_changes():
    home = trails(trail(**WRITES))
    assert watched(trail_regions={REGION: home}, event='cmk_deletion') == ('configured', True, [])
    reads = trail(EventSelectors=[{'ReadWriteType': 'ReadOnly', 'IncludeManagementEvents': True}])
    assert watched(trail_regions={REGION: trails(reads)}, event='cmk_deletion') == ('no_trail', False, [])
    assert watched(trail_regions={REGION: trails(reads)})[0] == 'unknown'


@pytest.mark.parametrize('selectors, expected', [
    ({'EventSelectors': [{**EVERYTHING['EventSelectors'][0], 'ExcludeManagementEventSources': ['kms.amazonaws.com']}]}, 'no_trail'),
    ({'EventSelectors': [], 'AdvancedEventSelectors': [{'FieldSelectors': [
        {'Field': 'eventCategory', 'Equals': ['Management']}, {'Field': 'eventSource', 'NotEquals': ['kms.amazonaws.com']}]}]}, 'no_trail'),
    ({'EventSelectors': [], 'AdvancedEventSelectors': [{'FieldSelectors': [
        {'Field': 'eventCategory', 'Equals': ['Management']}, {'Field': 'readOnly', 'Equals': ['false']}]}]}, 'configured'),
    ({'EventSelectors': [], 'AdvancedEventSelectors': [{'FieldSelectors': [
        {'Field': 'eventCategory', 'Equals': ['Management']}, {'Field': 'eventName', 'NotEquals': ['DisableKey']}]}]}, 'unknown')], ids=str)
def test_a_trail_can_leave_out_the_events_of_a_service(selectors, expected):
    home = {REGION: trails(trail(**selectors))}
    assert watched(trail_regions=home, event='cmk_deletion')[0] == expected


def test_without_cloudtrail_in_the_scan_nothing_is_known():
    entries = join({'cloudwatch': {'regions': {REGION: FULL}}})['cloudwatch']['watched_events']
    assert len(entries) == 14 and {entry['watched'] for entry in entries.values()} == {None}


def test_an_entry_names_everything_that_a_person_needs():
    services = join({'cloudwatch': {'regions': {REGION: FULL}}, 'cloudtrail': {'regions': {REGION: trails(trail())}}})
    assert services['cloudwatch']['watched_events']['root_usage']['chains'] == [{
        'trail': 'main', 'trail_arn': arn('cloudtrail', 'trail/main'), 'trail_region': REGION,
        'log_group_arn': arn('logs', 'log-group:trail:*'), 'filters': ['root'], 'alarms': ['root'], 'reason': None,
        'alarm_status': 'configured'}]
