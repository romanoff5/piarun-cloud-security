"""Evidence about GuardDuty."""


def classify_guardduty_region(region):
    """No detector in a fully enumerated Region; denials stay UNKNOWN."""
    if not isinstance(region, dict) or region.get('detector_census_status') != 'complete':
        return 'unknown'
    status = region.get('guardduty_status')
    if status == 'not_enabled':
        return 'insecure'
    if status in ('enabled', 'detector_disabled'):
        return 'secure'  # Detector exists; its state has a separate rule.
    return 'unknown'


def classify_guardduty_detector(detector):
    """Disabled is a confirmed finding; unknown and missing status never pass."""
    if not isinstance(detector, dict):
        return 'unknown'
    state = detector.get('status')
    if state == 'ENABLED':
        return 'secure'
    if state == 'DISABLED':
        return 'insecure'
    return 'unknown'


POLICIES = {
    'guardduty-region-enablement-v1': classify_guardduty_region,
    'guardduty-detector-state-v1': classify_guardduty_detector,
}
