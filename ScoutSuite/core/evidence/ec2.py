"""Evidence about EC2: instances, security groups and settings of a Region."""
from ScoutSuite.core.evidence.states import _classify_p2, _classify_p3b, _p4a_state, _secret_detection_status


def classify_ec2_user_data_secrets(instance):
    """Masked detections in readable user data; unreadable/undecodable stays UNKNOWN."""
    return _secret_detection_status(instance, 'user_data_secret_status')


def classify_ec2_direct_public_https(instance):
    """Direct inbound HTTPS is an exposure candidate, not verified reachability."""
    if not isinstance(instance, dict):
        return 'unknown'
    return {'exposed': 'insecure', 'not_exposed': 'secure',
            'not_applicable': 'not_applicable'}.get(
                instance.get('public_https_status'), 'unknown')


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


def classify_m10q_ec2_inspector(instance):
    """Missing from a complete Inspector listing is an evidence gap, not ineligibility."""
    if not isinstance(instance, dict):
        return 'unknown'
    evidence = instance.get('m10q_inspector')
    if not isinstance(evidence, dict):
        return 'unknown'
    state = evidence.get('state')
    if state == 'not_reported':
        return 'insecure'
    if state == 'active_observed':
        return 'secure'  # Active coverage record, not a completed scan.
    if state == 'not_applicable':
        return 'not_applicable'
    # Inactive records have their own Inspector rule. Do not double-count.
    return 'unknown'


def classify_p2_account_imds(resource):
    return _classify_p2(resource, 'account_imds_default_status',
                        ('not_required',), ('required', 'required_default'))


def classify_p2_sg_egress(resource):
    return _classify_p2(resource, 'egress_world_all_protocols_status',
                        ('unrestricted',), ('restricted',), ('not_applicable',))


def classify_p2_ssh_reuse(resource):
    return _classify_p2(resource, 'ssh_key_reuse_status',
                        ('reused',), ('unique',), ('not_applicable',))


def classify_p3d_broad_s3_read(resource):
    return _classify_p3b(resource, 's3_wildcard_read_status',
                         'broad_grant_candidate', 'no_broad_grant_observed')


def classify_p4a_ec2_detailed(resource):
    return _p4a_state(resource, 'detailed_monitoring_status',
                       ('basic',), ('detailed',), ('not_applicable',))


POLICIES = {
    'p4a-ec2-detailed-monitoring-v1': classify_p4a_ec2_detailed,
    'p3d-ec2-s3-broad-read-v1': classify_p3d_broad_s3_read,
    'p2-ec2-imds-account-default-v1': classify_p2_account_imds,
    'p2-ec2-sg-egress-v1': classify_p2_sg_egress,
    'p2-ec2-ssh-key-reuse-v1': classify_p2_ssh_reuse,
    'ec2-user-data-secrets-v1': classify_ec2_user_data_secrets,
    'm10q-ec2-inspector-coverage-v1': classify_m10q_ec2_inspector,
    'ec2-imds-v2-v1': classify_imds_v2,
    'ec2-direct-public-https-v1': classify_ec2_direct_public_https,
}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'ec2-imds-v2-v1': 'imds_v2_status',
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'ec2-direct-public-https-v1': 'POTENTIAL_NETWORK_EXPOSURE',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('public_https_status', 'backend_bypass_status')
