"""Evidence about CloudTrail: trails and events of the root user."""


def classify_cloudtrail_data_events(trail):
    """Unknown selectors are not evidence that CloudTrail data logging is on."""
    if not isinstance(trail, dict):
        return 'unknown'
    if trail.get('selector_collection_status') == 'failed':
        return 'unknown'
    enabled = trail.get('DataEventsEnabled')
    if enabled is True:
        return 'secure'
    if enabled is False:
        return 'insecure'
    return 'unknown'


def classify_cloudtrail_data_coverage(trail):
    """Avoid false clean when wildcard selector evidence was unavailable."""
    if not isinstance(trail, dict):
        return 'unknown'
    if trail.get('selector_collection_status') == 'failed':
        return 'unknown'
    # Two other rules report a trail that is stopped, and one without any data events (X-101).
    if trail.get('IsLogging') is False or trail.get('DataEventsEnabled') is False:
        return 'not_applicable'
    coverage = trail.get('wildcard_data_logging')
    if coverage is True:
        return 'secure'
    if coverage is False:
        return 'insecure'
    return 'unknown'


def classify_cloudtrail_root_write_event(event):
    if not isinstance(event,dict):
        return 'unknown'
    if event.get('root_identity_verified') is True and event.get('management_write_verified') is True:
        return 'insecure'  # Historical event observed, not proof of ongoing misuse.
    return 'unknown'


POLICIES = {
    'cloudtrail-root-write-history-v1': classify_cloudtrail_root_write_event,
    'cloudtrail-data-events-v1': classify_cloudtrail_data_events,
    'cloudtrail-data-coverage-v1': classify_cloudtrail_data_coverage,
}
