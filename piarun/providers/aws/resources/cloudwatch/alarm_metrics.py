"""Which alarms watch the metric of a metric filter."""
WORKS = {'enabled': True, 'disabled': False, 'not_applicable': False}


def alarms_after_filter(metric_filter, alarms):
    """{name of an alarm for a metric of the filter: whether it has an action that is turned on, or None if unknown}"""
    metrics = [_metric_of(item) for item in metric_filter.get('metric_transformations') or []]
    found = {}
    for alarm in alarms.values():
        watches = [_watches(alarm, metric) for metric in metrics]
        if set(watches) - {False}:
            works = WORKS.get(alarm.get('monitoring_action_status'))
            found[alarm['name']] = works if True in watches or works is False else None
    return found


def _metric_of(transformation):
    """(namespace, name, names of the dimensions)"""
    return transformation.get('metricNamespace'), transformation.get('metricName'), set(transformation.get('dimensions') or {})


def _watches(alarm, metric):
    """True, False, or None for an alarm that may see only a part.

    An expression can depend on more than this metric. A filter with dimensions fills a metric for each of their values, and
    an alarm watches one of them. An alarm without the dimensions, or with others, never gets a value.
    """
    namespace, name, dimensions = metric
    if not alarm.get('Metrics'):
        named = {dimension.get('Name') for dimension in alarm.get('Dimensions') or []}
        same = (alarm.get('Namespace'), alarm.get('MetricName')) == (namespace, name) and named == dimensions
        return None if same and dimensions else same
    for query in alarm['Metrics']:
        used = (query.get('MetricStat') or {}).get('Metric') or {}
        if (used.get('Namespace'), used.get('MetricName')) == (namespace, name) or str(name) in str(query.get('Expression')):
            return None
    return False
