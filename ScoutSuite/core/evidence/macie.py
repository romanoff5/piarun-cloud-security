"""Evidence about Macie: sessions, buckets and jobs."""


def classify_macie_session(region):
    if not isinstance(region, dict) or region.get('session_verified') is not True:
        return 'unknown'
    if region.get('session_status') == 'ENABLED':
        return 'secure'
    if region.get('session_status') in ('NOT_ENABLED', 'PAUSED'):
        return 'insecure'
    return 'unknown'


def classify_macie_configuration(region):
    if classify_macie_session(region) == 'insecure':
        return 'not_applicable'
    if (classify_macie_session(region) != 'secure'
            or region.get('automated_discovery_verified') is not True):
        return 'unknown'
    if region.get('automated_discovery_status') == 'ENABLED':
        return 'secure'  # Configuration only, not successful classification.
    if (region.get('automated_discovery_status') == 'DISABLED'
            and region.get('jobs_complete') is True
            and type(region.get('jobs_count')) is int and region['jobs_count'] >= 0):
        return 'insecure' if region['jobs_count'] == 0 else 'secure'
    return 'unknown'


def classify_macie_bucket(bucket):
    if isinstance(bucket, dict) and bucket.get('coverage_status') in (
            'ERROR', 'STALE_ACTIVITY', 'NO_RECENT_ACTIVITY_EVIDENCE', 'NO_MONITORING_CONFIGURED'):
        return 'insecure'
    # Recent activity does not establish that objects were classified successfully.
    return 'unknown'


def classify_macie_recency(job):
    if not isinstance(job, dict):
        return 'unknown'
    if job.get('type') == 'ONE_TIME':
        return 'not_applicable'
    if job.get('type') != 'SCHEDULED':
        return 'unknown'
    if job.get('stale') is True:
        return 'insecure'
    age = job.get('last_run_age_days')
    if type(age) in (int, float) and 0 <= age <= 45:
        return 'secure'  # Run recency only, not successful classification.
    return 'unknown'


def classify_macie_execution(job):
    if not isinstance(job, dict):
        return 'unknown'
    if job.get('execution_issue') is True:
        return 'insecure'
    if job.get('execution_success_evidence') is True:
        return 'secure'  # No reported execution errors, not content coverage.
    return 'unknown'


POLICIES = {
    'macie-session-v1': classify_macie_session,
    'macie-no-classification-v1': classify_macie_configuration,
    'macie-bucket-coverage-v1': classify_macie_bucket,
    'macie-job-recency-v1': classify_macie_recency,
    'macie-job-execution-v1': classify_macie_execution,
}
