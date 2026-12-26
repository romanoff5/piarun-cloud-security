"""Evidence about file systems of EFS."""


def classify_efs_encryption(filesystem):
    """AWS EFS DescribeFileSystems Encrypted state; missing is not clean."""
    if not isinstance(filesystem, dict):
        return 'unknown'
    value = filesystem.get('Encrypted')
    if value is True:
        return 'secure'
    if value is False:
        return 'insecure'
    return 'unknown'


POLICIES = {
    'cis71-efs-encryption-v1': classify_efs_encryption,
}
