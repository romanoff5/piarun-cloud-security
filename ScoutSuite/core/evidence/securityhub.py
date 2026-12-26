"""Evidence about Security Hub."""


def classify_securityhub_subscription(region):
    """Known subscription or explicit AWS not-subscribed response, not a permissions guess."""
    if not isinstance(region, dict):
        return 'unknown'
    status = region.get('hub_subscription_status')
    if status == 'enabled':
        return 'secure'
    if status == 'not_subscribed':
        return 'insecure'
    return 'unknown'


def classify_securityhub_standard(standard):
    """Only READY is healthy; FAILED/INCOMPLETE are confirmed unhealthy."""
    if not isinstance(standard, dict):
        return 'unknown'
    status = standard.get('status')
    if status == 'READY':
        return 'secure'
    if status in ('FAILED', 'INCOMPLETE'):
        return 'insecure'
    return 'unknown'


POLICIES = {
    'cis71-securityhub-subscription-v1': classify_securityhub_subscription,
    'securityhub-standard-state-v1': classify_securityhub_standard,
}
