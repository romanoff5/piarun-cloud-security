"""Evidence about IAM Access Analyzer."""


def classify_accessanalyzer_region(region):
    """No visible analyzer in a fully enumerated Region; denials stay UNKNOWN."""
    if not isinstance(region, dict) or region.get('analyzer_census_status') != 'complete':
        return 'unknown'
    status = region.get('analyzer_status')
    if status == 'not_configured':
        return 'insecure'
    if status in ('active', 'inactive_only'):
        return 'secure'  # Analyzer exists; its state has a separate rule.
    return 'unknown'


def classify_access_analyzer(analyzer):
    """Current account-visible analyzer state; CREATING or unknown is incomplete."""
    if not isinstance(analyzer, dict):
        return 'unknown'
    state = analyzer.get('status')
    if state == 'ACTIVE':
        return 'secure'
    if state in ('FAILED', 'DISABLED'):
        return 'insecure'
    return 'unknown'


POLICIES = {
    'accessanalyzer-region-configured-v1': classify_accessanalyzer_region,
    'access-analyzer-state-v1': classify_access_analyzer,
}
