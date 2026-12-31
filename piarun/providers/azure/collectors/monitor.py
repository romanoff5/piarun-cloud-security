"""Stable Azure Monitor alert and legacy subscription export metadata."""

from .api import CollectionOperation
from .catalog import CapabilityGap

_PROVIDER = '/subscriptions/{subscription}/providers/Microsoft.Insights'

OPERATIONS = (
    CollectionOperation(
        'loggingmonitoring.activity_log_alerts', f'{_PROVIDER}/activityLogAlerts', '2020-10-01', 'activity_log_alert',
        'Microsoft.Insights/activityLogAlerts/read', (
            'type', 'tags', 'properties.enabled', 'properties.scopes', 'properties.condition.allOf.field',
            'properties.condition.allOf.equals', 'properties.condition.allOf.containsAny',
            'properties.condition.allOf.anyOf.field', 'properties.condition.allOf.anyOf.equals',
            'properties.condition.allOf.anyOf.containsAny', 'properties.actions.actionGroups.actionGroupId',
        ),
    ),
    CollectionOperation(
        'loggingmonitoring.log_profiles', f'{_PROVIDER}/logprofiles', '2016-03-01', 'activity_log_profile',
        'Microsoft.Insights/logProfiles/read', (
            'type', 'tags', 'properties.categories', 'properties.locations', 'properties.retentionPolicy.enabled',
            'properties.retentionPolicy.days', 'properties.serviceBusRuleId', 'properties.storageAccountId',
        ),
    ),
)

GAPS = (
    CapabilityGap('loggingmonitoring', 'loggingmonitoring.subscription_diagnostic_settings', 'stable_api_unavailable'),
    CapabilityGap('loggingmonitoring', 'loggingmonitoring.resource_diagnostic_settings', 'stable_api_unavailable'),
    CapabilityGap('loggingmonitoring', 'loggingmonitoring.diagnostic_categories', 'stable_api_unavailable'),
    CapabilityGap('loggingmonitoring', 'loggingmonitoring.action_group_recipients', 'secret_bearing_response'),
)
