"""Evidence about AWS Backup: vaults, restore tests, and records of protected resources of other services."""
POLICIES = {}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'backup-workload-arn-evidence-v1': 'BACKUP_RESTORE_OBSERVATION',
    'backup-latest-restore-failure-v1': 'BACKUP_RESTORE_OBSERVATION',
    'backup-latest-validation-failure-v1': 'BACKUP_RESTORE_OBSERVATION',
    'backup-restore-testing-freshness-v1': 'BACKUP_RESTORE_OBSERVATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('latest_restore_job_status', 'latest_validation_status', 'restore_testing_schedule_status',
         'last_observed_restore_job_id', 'last_observed_restore_duration_minutes', 'rto_assessment_status')
