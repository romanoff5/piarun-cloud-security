"""What the report says about the evidence of a rule, for both engines: observations, summary, gaps and checked resources."""
from ScoutSuite.core.finding_cards import build_observation_checks, resource_identity


OUTCOMES = ('secure', 'insecure', 'unknown', 'not_applicable')
# An explicit allowlist of normalized, non-secret diagnostic attributes.
# Original IDs/ARNs are retained in local reports, never in public P4-F snapshots.
P5B_EVIDENCE_FIELDS = {
    'iam': ('arn', 'name', 'p4b_passrole_path_status', 'p4b_passrole_target_arns',
            'p4b_privileged_oidc_status', 'p4b2_user_passrole_status',
            'p4b2_user_assumerole_status', 'p4b2_role_assumerole_status',
            'p4b2_group_passrole_status', 'p4b2_oidc_audience_status',
            'p4b2_oidc_subject_status', 'p4b2_access_analyzer_status',
            'p5d_service_delegation_status', 'p5d_service_delegation_edges',
            'p5d_ecs_execution_review_status', 'p5d_eks_identity_status',
            'p6d_data_path_status', 'p6d_data_access_status', 'p6d_data_access_classes'),
    's3': ('name', 'arn', 'p5d_cross_account_status', 'p5d_cross_account_edges'),
    'kms': ('arn', 'p5d_cross_account_status', 'key_enabled',
            'policy_collection_status', 'grants_collection_status'),
    'eks': ('cluster_arn', 'oidc_issuer', 'p5d_workload_identity_status',
            'pod_identity_inventory_status'),
    'awslambda': ('arn', 'role_arn', 'p5d_resource_policy_review'),
    'cloudwatch': ('security_metric_alerting_status', 'metric_filters_collection_status',
                   'metric_alarms_collection_status', 'retention_status',
                   'retention_days', 'customer_kms_status'),
    'ec2': ('public_https_status', 'backend_bypass_status'),
    'elbv2': ('backend_bypass_status', 'https_hostname_coverage_status',
              'https_hostnames_checked', 'https_hostname_mismatches'),
    'backup': ('latest_restore_job_status', 'latest_validation_status',
               'restore_testing_schedule_status', 'last_observed_restore_job_id',
               'last_observed_restore_duration_minutes', 'rto_assessment_status'),
    'acm': ('arn', 'DomainName', 'SubjectAlternativeNames', 'expiry_status',
            'renewal_review_status'),
}


def _p5b_facts(resource, service):
    """Only approved simple values; never copy arbitrary source objects or secrets."""
    if not isinstance(resource, dict):
        return {}
    result = {}
    for field in P5B_EVIDENCE_FIELDS.get(service, ()):
        value = resource.get(field)
        if type(value) in (str, bool, int, float) or (
                isinstance(value, list) and all(type(item) is str for item in value)):
            result[field] = value
    return result


def _place_of(path):
    """(service, Region) of the *evaluated* resource. More precise than a global issue for all AWS Regions."""
    service, *rest = path.split('.', 3)
    return service, rest[1] if len(rest) > 1 and rest[0] == 'regions' else 'global'


def note_checked(context, path, outcome):
    if context is not None and context.provider == 'aws':
        context.record_evidence_observation(*_place_of(path), path, outcome)


def observation_of(policy, resource, services, path, outcome):
    """What the report says about one insecure or unknown resource."""
    return {
        'resource_path': path,
        'outcome': outcome,
        'evidence_policy': policy,
        'observed_attributes': _p5b_facts(resource, path.split('.')[0]),
        'resource_identity': resource_identity(resource, path),
        'predicate_checks': build_observation_checks(policy, resource, services, path, outcome),
    }


def _assessment_status(counts):
    if counts['unknown']:
        return 'incomplete'
    # No applicable resources, not a compliance pass.
    return 'evaluated' if counts['secure'] + counts['insecure'] else 'not_applicable'


def summary_of(rule, policy, counts, observations, context):
    """The evidence of a rule as the report has it. Every unknown resource is a gap of its actual Region."""
    unknown_paths = [seen['resource_path'] for seen in observations if seen['outcome'] == 'unknown']
    if context is not None:
        for path in unknown_paths:
            context.record_collection_issue(
                'partial', rule.path.split('.')[0], 'RuleEvidenceUnknown', region=_place_of(path)[1])
    return {
        'version': 1,
        'policy': policy,
        'assessment_status': _assessment_status(counts),
        'counts': counts,
        'unknown_resources': unknown_paths,
        'observations': observations,
        'evaluated_resources': counts['secure'] + counts['insecure'],
        'compliance_verified': False,
    }
