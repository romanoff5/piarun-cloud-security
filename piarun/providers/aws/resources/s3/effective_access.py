"""What the public access blocks of the account and of a bucket mean together."""
from piarun.providers.aws.resources.s3.exposure import annotate_bucket_exposure, combine_public_access_blocks

FLAGS = ('BlockPublicAcls', 'IgnorePublicAcls', 'BlockPublicPolicy', 'RestrictPublicBuckets')


def _review(pab):
    # A single observed false setting is a configuration gap.
    # Unknown settings must not be treated as all public access blocked.
    if any(pab.get(name) is False for name in FLAGS):
        return 'missing'
    return 'complete' if all(pab.get(name) is True for name in FLAGS) else 'unknown'


def add_effective_access(account, buckets):
    """Put the effective settings into every bucket, next to its own ones."""
    for bucket in buckets:
        # Keep raw bucket settings separate from the computed effective
        # account+bucket values. Never mutate the SDK response in-place.
        original = bucket.get('public_access_block_configuration')
        bucket['bucket_public_access_block_configuration'] = dict(original) if isinstance(original, dict) else None
        bucket['public_access_block_configuration'] = combine_public_access_blocks(account, original)
        bucket['effective_bpa_review'] = _review(bucket['public_access_block_configuration'])
        annotate_bucket_exposure(bucket)
