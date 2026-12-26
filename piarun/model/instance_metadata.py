"""Whether an instance answers requests for its metadata without a session token (IMDSv1)."""


def classify_imds_v2(instance):
    """Classify effective per-instance metadata settings from DescribeInstances."""
    if not isinstance(instance, dict):
        return 'unknown'
    options = instance.get('metadata_options')
    if not isinstance(options, dict) or not options:
        return 'unknown'
    if options.get('State') not in (None, 'applied'):
        return 'unknown'
    endpoint = options.get('HttpEndpoint')
    if endpoint == 'disabled':
        return 'not_applicable'
    if endpoint not in (None, 'enabled'):
        return 'unknown'
    tokens = options.get('HttpTokens')
    if tokens == 'required':
        return 'secure'
    if tokens == 'optional':
        return 'insecure'
    return 'unknown'
