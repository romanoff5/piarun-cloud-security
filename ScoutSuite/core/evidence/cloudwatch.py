"""Evidence about CloudWatch: alarms and log groups."""
POLICIES = {}
BOUND = {}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'cloudwatch-security-metric-alerting-v1': 'LOCAL_MONITORING_CONFIGURATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('security_metric_alerting_status', 'metric_filters_collection_status', 'metric_alarms_collection_status',
         'retention_status', 'retention_days', 'customer_kms_status')
