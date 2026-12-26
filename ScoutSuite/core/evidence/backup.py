"""Evidence about AWS Backup: vaults, restore tests, and records of protected resources of other services."""
from ScoutSuite.core.evidence.states import _p3a_status


def classify_backup_protected_resource(resource):
    """AWS Backup protected-resource *record*, not overall backup compliance."""
    if not isinstance(resource,dict):
        return 'unknown'
    status=resource.get('p1_backup_evidence_status')
    if status=='not_reported':
        return 'insecure'
    if status=='protected_record_observed':
        return 'secure'  # Exact AWS Backup inventory record only.
    if status=='not_applicable':
        return 'not_applicable'
    return 'unknown'


def classify_backup_vault_lock(vault):
    """Only explicit Vault Lock state is evidence; absent does not imply clean."""
    if not isinstance(vault, dict):
        return 'unknown'
    state = vault.get('locked')
    if state is True:
        return 'secure'
    if state is False:
        return 'insecure'
    return 'unknown'


def classify_p3a_backup_failed(resource):
    return _p3a_status(resource, 'latest_restore_job_status', ('failed',),
                       ('completed',))


def classify_p3a_backup_validation(resource):
    return _p3a_status(resource, 'latest_validation_status', ('failed',),
                       ('successful',))


def classify_p3a_backup_freshness(resource):
    return _p3a_status(resource, 'restore_testing_schedule_status',
                       ('stale', 'never_executed_stale'), ('recent',),
                       ('not_yet_due',))


POLICIES = {
    'backup-latest-restore-failure-v1': classify_p3a_backup_failed,
    'backup-latest-validation-failure-v1': classify_p3a_backup_validation,
    'backup-restore-testing-freshness-v1': classify_p3a_backup_freshness,
    'backup-vault-lock-v1': classify_backup_vault_lock,
    'backup-workload-arn-evidence-v1': classify_backup_protected_resource,
}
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
