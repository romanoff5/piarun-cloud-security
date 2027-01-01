"""Whether somebody is told of the security events that the CIS AWS Foundations Benchmark asks to watch.

An event is watched if a trail of all Regions records it and sends it to a log group of this account, a metric filter there
counts it, and an alarm for this metric has an action that is turned on. Each link can be missing or unknown. As in Security
Hub, the question is asked once for the account and not for each Region, because one trail is enough for all.
https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html
"""
from piarun.providers.aws.resources.cloudtrail.data_coverage import BOTH
from piarun.providers.aws.resources.cloudtrail.management_events import CHANGES, records_management_events
from piarun.providers.aws.resources.cloudwatch.alarm_metrics import alarms_after_filter
from piarun.providers.aws.resources.cloudwatch.filter_patterns import EVENTS

UNKNOWN, CONFIGURED = 'unknown', 'configured'
MISSING = ('no_trail', 'no_log_group', 'no_filter', 'no_alarm', 'no_action')  # From the first missing link to the last.
# The service that writes the event, if only one does.
SOURCES = {'cmk_deletion': 'kms', 's3_policy_changes': 's3', 'aws_configuration_changes': 'config',
           'iam_policy_changes': 'iam', 'cloudtrail_configuration_changes': 'cloudtrail', 'security_group_changes': 'ec2',
           'nacl_changes': 'ec2', 'network_gateways_changes': 'ec2', 'route_table_changes': 'ec2', 'vpc_changes': 'ec2'}


def name_watched_events(data):
    """Add `watched_events` to CloudWatch, with one entry for each event."""
    trails, complete = _trails(data)
    data.services['cloudwatch']['watched_events'] = {
        event: _entry(event, [_chain(data, event, trail) for trail in trails], complete) for event in EVENTS}


def _entry(event, chains, complete):
    chains = [chain for chain in chains if chain]
    found = {chain['alarm_status'] for chain in chains}
    if CONFIGURED in found:
        status = CONFIGURED
    elif UNKNOWN in found or not complete:
        status = UNKNOWN
    else:
        status = max(found, key=MISSING.index, default=MISSING[0])
    return {'id': event, 'name': event.replace('_', ' '), 'alarm_status': status, 'trails_complete': complete,
            'watched': {CONFIGURED: True, UNKNOWN: None}.get(status, False), 'chains': chains}


def _trails(data):
    """(trails, whether these are all). Other Regions only link to a trail, so a link without its trail is one that is missing."""
    regions = data.services.get('cloudtrail', {}).get('regions', {})
    listed = [(name, trail) for name, region in regions.items() for trail in region['trails'].values()]
    unseen = any('scout_link' in trail and trail.get('HomeRegion') not in regions for _, trail in listed)
    complete = bool(regions) and not unseen and all(
        region.get('trails_inventory_status') == 'complete' for region in regions.values())
    return [{'region': name, **trail} for name, trail in listed if 'scout_link' not in trail], complete


def _chain(data, event, trail):
    """How far the event gets with this trail, or None if the trail does not record it."""
    source = SOURCES.get(event)
    recorded = records_management_events(trail, source and f'{source}.amazonaws.com', CHANGES if source else BOTH)
    if trail.get('IsLogging') is False or recorded is False:
        return None
    group = trail.get('CloudWatchLogsLogGroupArn')
    chain = {'trail': trail['name'], 'trail_arn': trail.get('TrailARN'), 'trail_region': trail['region'],
             'log_group_arn': group, 'filters': [], 'alarms': [], 'reason': None}
    if _account_of(trail.get('TrailARN')) != data.account_id:
        return chain | {'alarm_status': UNKNOWN, 'reason': 'trail_of_another_account'}
    if not group:
        return chain | {'alarm_status': 'no_log_group'}
    if _account_of(group) != data.account_id:
        return chain | {'alarm_status': UNKNOWN, 'reason': 'log_group_of_another_account'}
    chain |= _after_log_group(data.services['cloudwatch']['regions'].get(group.split(':')[3]), event, group.split(':')[6])
    doubt = _doubt(trail, recorded)
    return chain | {'alarm_status': UNKNOWN, 'reason': doubt} if doubt and chain['alarm_status'] == CONFIGURED else chain


def _account_of(arn):
    parts = str(arn).split(':')
    return parts[4] if len(parts) > 5 else None


def _doubt(trail, recorded):
    """Why events may not reach the log group of a trail, or None."""
    if trail.get('IsLogging') is None:
        return 'trail_status_unknown'
    if recorded is None:
        return 'recorded_events_unknown_or_partial'
    if trail.get('LatestCloudWatchLogsDeliveryError'):
        return 'delivery_to_log_group_failed'
    return None if trail.get('IsMultiRegionTrail') else 'trail_of_one_region'


def _after_log_group(region, event, group):
    """The filters and alarms for the event in this log group. Its Region also holds the metric and the alarm."""
    if region is None:
        return {'alarm_status': UNKNOWN, 'reason': 'region_not_scanned'}
    filters = [found for found in region['metric_filters'].values()
               if found['log_group_name'] == group and event in found.get('security_pattern_categories', ())]
    if not filters:
        known = region.get('metric_filters_collection_status') == 'complete'
        return {'alarm_status': 'no_filter'} if known else {'alarm_status': UNKNOWN, 'reason': 'filters_not_all_read'}
    followers = {name: works for found in filters for name, works in alarms_after_filter(found, region['alarms']).items()}
    return {'filters': [found['name'] for found in filters], 'alarms': sorted(followers),
            **_status_of(followers, region.get('metric_alarms_collection_status') == 'complete')}


def _status_of(followers, complete):
    if True in followers.values():
        return {'alarm_status': CONFIGURED}
    if None in followers.values():
        return {'alarm_status': UNKNOWN, 'reason': 'alarm_needs_review'}
    if not complete:
        return {'alarm_status': UNKNOWN, 'reason': 'alarms_not_all_read'}
    return {'alarm_status': 'no_action' if followers else 'no_alarm'}
