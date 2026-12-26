"""Evidence about S3: buckets and access points, and access from other accounts to them and to KMS keys."""
POLICIES = {}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p5d-cross-account-v1': 'POTENTIAL_ATTACK_PATH',
    'm10q-s3-backup-evidence-v1': 'BACKUP_RESTORE_OBSERVATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('name', 'arn', 'p5d_cross_account_status', 'p5d_cross_account_edges')
