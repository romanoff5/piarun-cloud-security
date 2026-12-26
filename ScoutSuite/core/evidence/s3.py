"""Evidence about S3: buckets and access points, and access from other accounts to them and to KMS keys."""
from ScoutSuite.core.evidence.states import _classify_p3b, _p5d_state


def classify_s3_encryption(bucket):
    """Check observed new-write encryption, not all historical S3 objects."""
    if not isinstance(bucket, dict):
        return 'unknown'
    evidence = bucket.get('encryption_evidence')
    algorithm = bucket.get('default_encryption_algorithm')
    enabled = bucket.get('default_encryption_enabled')
    if (enabled is True and evidence in ('api', 'aws_baseline')
            and algorithm in ('AES256', 'aws:kms', 'aws:kms:dsse')):
        return 'secure'
    # A positively observed disabled configuration could be insecure, but
    # absence of an explicit configuration is SSE-S3 since January 2023.
    if enabled is False and evidence == 'api':
        return 'insecure'
    return 'unknown'


def classify_s3_block_public_access(bucket):
    """Evaluate effective S3 BPA across the four flags, never infer no public access."""
    if not isinstance(bucket, dict):
        return 'unknown'
    state = bucket.get('effective_bpa_review')
    if state == 'complete':
        return 'secure'
    if state == 'missing':
        return 'insecure'
    return 'unknown'


def classify_s3_secure_transport(bucket):
    if not isinstance(bucket, dict):
        return 'unknown'
    status = bucket.get('secure_transport_enabled')
    if status is True:
        return 'secure'
    if status is False:
        return 'insecure'
    return 'unknown'


def classify_s3_bucket_exposure(bucket):
    if not isinstance(bucket, dict):
        return 'unknown'
    state = bucket.get('public_exposure_status')
    if state == 'exposed':
        return 'insecure'
    if state == 'no_bucket_level_exposure_detected':
        return 'secure'
    return 'unknown'


def classify_m10q_s3_backup(bucket):
    """A recovery point and past job do not prove an ongoing backup schedule."""
    if not isinstance(bucket, dict):
        return 'unknown'
    evidence = bucket.get('m10q_backup')
    if not isinstance(evidence, dict):
        return 'unknown'
    if evidence.get('state') in ('not_reported', 'partial_evidence'):
        return 'insecure'
    return 'unknown'


def classify_m10q_s3_target_reference(point):
    """A missing target is actionable only with verified own-account census."""
    if not isinstance(point, dict):
        return 'unknown'
    evidence = point.get('m10q_bucket_target')
    if not isinstance(evidence, dict):
        return 'unknown'
    status = evidence.get('status')
    if status in ('not_in_local_bucket_inventory',
                  'not_in_local_directory_bucket_inventory'):
        return 'insecure'
    if status in ('observed_local_bucket', 'observed_directory_bucket'):
        return 'secure'  # Inventory reference, NOT evidence of safe access.
    if status == 'foreign_account':
        return 'not_applicable'
    return 'unknown'


def classify_p3b_object_lock(resource):
    return _classify_p3b(resource, 'object_lock_status', 'absent', 'enabled')


def classify_p3b_object_lock_default_retention(resource):
    return _classify_p3b(resource, 'object_lock_default_retention_status',
                         'missing', 'configured')


def classify_p5d_cross_account(resource):
    return _p5d_state(resource, 'p5d_cross_account_status')


POLICIES = {
    'p5d-cross-account-v1': classify_p5d_cross_account,
    'p3b-s3-object-lock-v1': classify_p3b_object_lock,
    'p3b-s3-object-lock-retention-v1': classify_p3b_object_lock_default_retention,
    'cis71-s3-bpa-v1': classify_s3_block_public_access,
    'm10q-s3-target-reference-v2': classify_m10q_s3_target_reference,
    'm10q-s3-backup-evidence-v1': classify_m10q_s3_backup,
    's3-new-write-encryption-v1': classify_s3_encryption,
    's3-secure-transport-v1': classify_s3_secure_transport,
    's3-bucket-level-exposure-v1': classify_s3_bucket_exposure,
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p5d-cross-account-v1': 'POTENTIAL_ATTACK_PATH',
    'm10q-s3-backup-evidence-v1': 'BACKUP_RESTORE_OBSERVATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('name', 'arn', 'p5d_cross_account_status', 'p5d_cross_account_edges')
