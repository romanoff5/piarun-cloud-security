"""Stable Microsoft Defender for Cloud subscription posture evidence."""

from .api import CollectionOperation
from .catalog import CapabilityGap

_PROVIDER = '/subscriptions/{subscription}/providers/Microsoft.Security'

OPERATIONS = (
    CollectionOperation(
        'securitycenter.pricings', f'{_PROVIDER}/pricings', '2024-01-01', 'defender_pricing',
        'Microsoft.Security/pricings/read', (
            'type', 'properties.pricingTier', 'properties.subPlan', 'properties.enablementTime',
            'properties.freeTrialRemainingTime', 'properties.inherited', 'properties.inheritedFrom',
            'properties.enforce', 'properties.resourcesCoverageStatus', 'properties.deprecated',
            'properties.replacedBy', 'properties.extensions.name', 'properties.extensions.isEnabled',
            'properties.extensions.operationStatus.code',
        ),
    ),
    CollectionOperation(
        'securitycenter.assessments', f'{_PROVIDER}/assessments', '2021-06-01', 'defender_assessment',
        'Microsoft.Security/assessments/read', (
            'type', 'properties.displayName', 'properties.resourceDetails.id', 'properties.resourceDetails.source',
            'properties.status.code', 'properties.status.cause', 'properties.status.firstEvaluationDate',
            'properties.status.statusChangeDate',
        ),
        arm_extensions=True,
    ),
)

GAPS = (
    CapabilityGap('securitycenter', 'securitycenter.notification_contacts', 'stable_api_unavailable'),
    CapabilityGap('securitycenter', 'securitycenter.resource_plan_coverage', 'scope_not_collected'),
)
