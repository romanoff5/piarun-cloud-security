"""Evidence about CloudWatch: alarms and log groups."""
from ScoutSuite.core.evidence.states import _classify_p2


def classify_cloudwatch_security_metric_alerting(region):
    """No false PASS for incomplete inventories or unverified filter-alarm links."""
    if not isinstance(region, dict):
        return 'unknown'
    if (region.get('metric_filters_collection_status') != 'complete'
            or region.get('metric_alarms_collection_status') != 'complete'):
        return 'unknown'
    state = region.get('security_metric_alerting_status')
    if state in ('missing', 'unlinked_security_filters'):
        return 'insecure'
    # Alternative filter syntax, metric math, and apparent linked alarms all
    # require manual end-to-end verification; none is a verified PASS.
    return 'unknown'


def classify_p2_log_retention(resource):
    return _classify_p2(resource, 'retention_status', ('unlimited',), ('configured',))


def classify_p2_log_kms(resource):
    return _classify_p2(resource, 'customer_kms_status', ('aws_managed',), ('customer_kms',))


def classify_p2_alarm_actions(resource):
    return _classify_p2(resource, 'monitoring_action_status',
                        ('disabled',), ('enabled',), ('not_applicable',))


def classify_policy_log_retention(resource, maximum_days):
    """Compare observed retention to an explicit organizational maximum."""
    if not isinstance(resource, dict):
        return 'unknown'
    state = resource.get('retention_status')
    if state == 'unlimited':
        return 'insecure'
    if state != 'configured':
        return 'unknown'
    days = resource.get('retention_days')
    if type(days) is not int or days <= 0:
        return 'unknown'
    return 'insecure' if days > maximum_days else 'secure'


def _retention_classifier(rule):
    if getattr(rule, 'filename', None) != 'cloudwatch-log-group-retention-exceeds-policy.json':
        raise ValueError('Unexpected retention policy filename')
    args = getattr(rule, 'args', [])
    if (not isinstance(args, list) or len(args) != 1
            or not isinstance(args[0], str) or not args[0].isdecimal()
            or not 1 <= int(args[0]) <= 3650):
        # Without a configured maximum nobody can judge a log group. An account
        # without log groups is still not applicable, not a failed rule. An
        # approved policy profile fails validation before reaching here.
        return lambda resource: 'unknown'
    maximum = int(args[0])
    return lambda resource: classify_policy_log_retention(resource, maximum)


POLICIES = {
    'p2-cloudwatch-log-retention-v1': classify_p2_log_retention,
    'p2-cloudwatch-customer-kms-v1': classify_p2_log_kms,
    'p2-cloudwatch-alarm-actions-v1': classify_p2_alarm_actions,
    'cloudwatch-security-metric-alerting-v1': classify_cloudwatch_security_metric_alerting,
}
# The classifier depends on the rule file or its arguments.
BOUND = {
    'aws-policy-log-retention-max-v1': _retention_classifier,
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'cloudwatch-security-metric-alerting-v1': 'LOCAL_MONITORING_CONFIGURATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('security_metric_alerting_status', 'metric_filters_collection_status', 'metric_alarms_collection_status',
         'retention_status', 'retention_days', 'customer_kms_status')
