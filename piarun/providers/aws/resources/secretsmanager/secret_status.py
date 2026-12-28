"""Whether a secret is used and rotated, and who can read it.

Derived single-field statuses keep rule conditions and evidence classifiers in
agreement: rotation_status, unused_status and policy_exposure. Original
SDK values (dates, ARNs, tags, rotation rules, policy) are preserved alongside.
"""
from datetime import datetime, timezone

from piarun.providers.aws.resources.policy_exposure import analyze_policy

UNUSED_AFTER_DAYS = 90


def _date(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return None


def unused_status(secret, as_of):
    """in_use, unused, recently_created, scheduled_for_deletion or unknown."""
    if secret.get('deleted_date') is not None:
        return 'scheduled_for_deletion', None
    accessed = _date(secret.get('last_accessed_date'))
    if accessed is not None:
        days = (as_of.date() - accessed.date()).days
        return ('unused' if days > UNUSED_AFTER_DAYS else 'in_use'), days
    if secret.get('last_accessed_date') is not None:
        return 'unknown', None
    # AWS omits LastAccessedDate when the secret was never retrieved in the Region.
    created = _date(secret.get('created_date'))
    if created is None or secret.get('details_status') != 'complete':
        return 'unknown', None
    if (as_of.date() - created.date()).days > UNUSED_AFTER_DAYS:
        return 'unused', None
    return 'recently_created', None


def rotation_status(secret):
    if secret.get('deleted_date') is not None:
        return 'scheduled_for_deletion'
    enabled = secret.get('rotation_enabled')
    if enabled is True:
        return 'enabled'
    if enabled is False:
        return 'disabled'
    # DescribeSecret omits RotationEnabled when rotation was never configured.
    return 'disabled' if secret.get('details_status') == 'complete' else 'unknown'


def _rotation(secret, raw_secret):
    rules = raw_secret.get('RotationRules') if isinstance(raw_secret.get('RotationRules'), dict) else {}
    return {'rotation': secret['rotation_enabled'] is True,  # Legacy boolean field.
            'rotation_interval': rules.get('AutomaticallyAfterDays'),
            'rotation_schedule': rules.get('ScheduleExpression'),
            'rotation_window': rules.get('Duration'),
            'rotation_status': rotation_status(secret)}


def _access(secret, raw_secret):
    policy, status = raw_secret.get('policy') or {}, raw_secret.get('_policy_status', 'unknown')
    arn_parts = (secret['arn'] or '').split(':')
    account_id = arn_parts[4] if len(arn_parts) > 5 else None
    exposure, principals = analyze_policy(policy, status, account_id)
    return {'policy': policy, 'policy_status': status, 'policy_exposure': exposure, 'policy_external_principals': principals}


def add_statuses(secret, raw_secret, as_of):
    """Add what follows from the fields of a secret: versions, key type, rotation, use and access.

    secret: with `arn`, `kms`, `rotation_enabled`, `created_date`, `last_accessed_date` and `deleted_date`.
    raw_secret: as the facade delivers it.
    """
    secret['secret_versions_to_stages'] = raw_secret.get('SecretVersionsToStages') or raw_secret.get('VersionIdsToStages')
    secret['kms_key_type'] = 'aws_managed' if secret['kms'] in (None, '', 'alias/aws/secretsmanager') else 'customer_managed'
    secret['details_status'] = raw_secret.get('_details_status', 'unknown')
    secret.update(_rotation(secret, raw_secret))
    secret['unused_status'], secret['days_since_last_access'] = unused_status(secret, as_of)
    secret['unused_threshold_days'] = UNUSED_AFTER_DAYS
    secret.update(_access(secret, raw_secret))
