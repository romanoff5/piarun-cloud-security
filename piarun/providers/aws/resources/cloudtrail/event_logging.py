"""Which events a trail records, and whether its status is known."""
from piarun.providers.aws.resources.cloudtrail.data_coverage import records_every_data_event, selector_values


def add_event_logging(trail):
    """Add what the selectors and the status of a trail mean."""
    add_missing_status(trail)

    # Selector collection failure is not the same as no events configured.
    if trail.get('selector_collection_status') == 'failed':
        trail['DataEventsEnabled'] = None
        trail['ManagementEventsEnabled'] = None
        trail['wildcard_data_logging'] = None
        return

    basic = trail.get('EventSelectors') or []
    advanced = trail.get('AdvancedEventSelectors') or []
    data_enabled = any(
        bool(selector.get('DataResources'))
        for selector in basic
    )
    management_enabled = any(
        selector.get('IncludeManagementEvents') is True
        for selector in basic
    )
    for selector in advanced:
        categories = selector_values(
            selector, 'eventCategory', 'Equals'
        )
        data_enabled = data_enabled or 'Data' in categories
        management_enabled = management_enabled or 'Management' in categories

    trail['DataEventsEnabled'] = data_enabled
    trail['ManagementEventsEnabled'] = management_enabled
    trail['wildcard_data_logging'] = None if trail['IsLogging'] is None else data_logging_status(trail)


def add_missing_status(trail):
    """AWS leaves out what never happened. That means nothing if the status itself was refused."""
    for key in ('KmsKeyId', 'IsLogging', 'StartLoggingTime', 'StopLoggingTime',
                'LatestDeliveryTime', 'LatestDeliveryError', 'LatestCloudWatchLogsDeliveryError',
                'LatestNotificationTime', 'LatestNotificationError'):
        trail.setdefault(key, None)
    if trail['IsLogging'] is not None:
        trail.setdefault('LatestCloudWatchLogsDeliveryTime', None)


def data_logging_status(trail):
    """Whether the trail records the data events of every bucket or function now.

    A late delivery to CloudWatch Logs does not matter here: the events are in the bucket, and another rule finds it (X-15).
    """
    if not trail.get('IsLogging'):
        return False
    return records_every_data_event(trail)
