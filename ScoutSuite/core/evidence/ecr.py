"""Evidence about ECR: repositories and the scan settings of a registry."""


def classify_ecr_registry_scanning(registry):
    if not isinstance(registry, dict):
        return 'unknown'
    if registry.get('scan_type') == 'ENHANCED':
        return 'secure'
    if registry.get('scan_type') == 'BASIC':
        return 'insecure'
    return 'unknown'


def classify_ecr_tag_mutability(repository):
    """Only plain MUTABLE is an actionable tag-overwrite configuration warning."""
    if not isinstance(repository, dict):
        return 'unknown'
    mode = repository.get('image_tag_mutability')
    if mode == 'MUTABLE':
        return 'insecure'
    if mode == 'IMMUTABLE':
        return 'secure'
    # Mixed policies, absent data and unexpected values require review.
    return 'unknown'


def classify_m10q_ecr_image_scanning(repository):
    """Config and Inspector enrollment never prove a particular image was scanned."""
    if not isinstance(repository, dict):
        return 'unknown'
    if repository.get('m10q_repository_scan_gap_candidate') is True:
        return 'insecure'
    return 'unknown'


POLICIES = {
    'm10q-ecr-image-scan-evidence-v1': classify_m10q_ecr_image_scanning,
    'ecr-tag-mutability-v1': classify_ecr_tag_mutability,
    'ecr-registry-scanning-v1': classify_ecr_registry_scanning,
}
