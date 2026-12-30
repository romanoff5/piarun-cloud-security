"""Which events a trail records, and whether its status is known."""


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


def selector_values(selector, field, operator):
    values = []
    for item in selector.get('FieldSelectors', []):
        if item.get('Field') == field:
            values.extend(item.get(operator, []) or [])
    return values


def data_logging_status(trail):
    """Whether the trail records the data events of every bucket or function now.

    A late delivery to CloudWatch Logs does not matter here: the events are in the bucket, and another rule finds it (X-15).
    """
    if not trail.get('IsLogging'):
        return False
    return (any(_basic_covers_all(selector) for selector in trail.get('EventSelectors') or [])
            or any(_advanced_covers_all(selector) for selector in trail.get('AdvancedEventSelectors') or []))


def _basic_covers_all(selector):
    for resource in selector.get('DataResources') or []:
        if resource.get('Type') in ('AWS::S3::Object', 'AWS::Lambda::Function'):
            arn_values = resource.get('Values') or []
            if any(value in ('arn:aws:s3', 'arn:aws:lambda',
                             'arn:aws-us-gov:s3', 'arn:aws-cn:s3',
                             'arn:aws-us-gov:lambda', 'arn:aws-cn:lambda')
                   for value in arn_values):
                return True
    return False


def _advanced_covers_all(selector):
    if 'Data' not in selector_values(selector, 'eventCategory', 'Equals'):
        return False
    kinds = selector_values(selector, 'resources.type', 'Equals')
    if not any(kind in ('AWS::S3::Object', 'AWS::Lambda::Function')
               for kind in kinds):
        return False
    # An explicit resources.ARN restriction cannot prove wildcard
    # coverage unless it starts at the service-wide prefix.
    filters = [
        item for item in selector.get('FieldSelectors', [])
        if item.get('Field') == 'resources.ARN'
    ]
    return not filters or any(
        value in ('arn:aws:s3:::', 'arn:aws-us-gov:s3:::',
                  'arn:aws-cn:s3:::', 'arn:aws:lambda:',
                  'arn:aws-us-gov:lambda:',
                  'arn:aws-cn:lambda:')
        for item in filters for value in item.get('StartsWith', []) or [])
