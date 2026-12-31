"""An opt-in policy contract for AWS compliance-review findings."""
import re


COMPLIANCE_PROFILE_ID = "aws-compliance-policy"
POLICY_RULE_REQUIREMENTS = {
 "vpc-default-with-igw-and-no-network-interfaces-review.json": "disallow_unused_default_vpc_with_igw",
 "rds-instance-enhanced-monitoring-disabled-review.json": "require_rds_enhanced_monitoring",
 "rds-instance-detailed-query-metrics-disabled-review.json": "require_rds_detailed_query_metrics",
 "rds-instance-iam-database-auth-disabled-review.json": "require_rds_iam_db_auth",
 "rds-instance-monitoring-auth-all-disabled-review.json": "require_rds_observability_and_iam_auth",
 "ssm-document-public-sharing-permitted-review.json": "require_ssm_public_document_sharing_blocked",
 "ec2-running-instance-detailed-monitoring-disabled-review.json": "require_ec2_detailed_monitoring",
 "cloudwatch-log-group-unlimited-retention.json": "require_finite_cloudwatch_retention",
 "cloudwatch-log-group-no-customer-kms.json": "require_cloudwatch_customer_kms",
 "ec2-running-instances-share-ssh-key-name.json": "disallow_shared_ec2_key_name",
 "ec2-security-group-all-egress-to-world.json": "require_restricted_ec2_egress",
 "athena-workgroup-results-kms-not-enforced.json": "require_athena_result_kms",
 "glue-catalog-kms-not-configured.json": "require_glue_catalog_kms",
 "cloudwatch-log-group-retention-exceeds-policy.json": "max_cloudwatch_retention_days",
}
BOOLEAN_REQUIREMENTS = frozenset(v for v in POLICY_RULE_REQUIREMENTS.values()
                                 if v != "max_cloudwatch_retention_days")


def validate_compliance_thresholds(profile):
    """Reject ambiguous or unsupported compliance requirements, never fall back."""
    values = profile.get("policy_thresholds")
    if not isinstance(values, dict) or not values:
        raise ValueError("Missing explicit policy_thresholds")
    if set(values) - (BOOLEAN_REQUIREMENTS | {"max_cloudwatch_retention_days"}):
        raise ValueError("Unknown policy threshold")
    maximum = values.get("max_cloudwatch_retention_days")
    if maximum is not None and (type(maximum) is not int or not 1 <= maximum <= 3650):
        raise ValueError("Retention maximum must be an integer from 1 to 3650")
    selected = profile.get("rules")
    if not isinstance(selected, dict) or not selected:
        raise ValueError("No explicit compliance rules selected")
    if set(selected) - set(POLICY_RULE_REQUIREMENTS):
        raise ValueError("Non-policy rule in compliance profile")
    for filename, entries in selected.items():
        if not isinstance(entries, list) or len(entries) != 1:
            raise ValueError("Exactly one policy rule version required")
        config = entries[0]
        if (not isinstance(config, dict) or config.get("enabled") is not True
                or config.get("level") not in ("warning", "danger")):
            raise ValueError("Enabled rule and explicit severity are required")
        requirement = POLICY_RULE_REQUIREMENTS[filename]
        if requirement == "max_cloudwatch_retention_days":
            if type(maximum) is not int or config.get("args") != [str(maximum)]:
                raise ValueError("Retention threshold and rule argument must match")
        elif values.get(requirement) is not True:
            raise ValueError("Selected policy rule must have an explicit true requirement")


class PolicyProfileError(ValueError):
    """Invalid opt-in policy profile; never fall back to an empty ruleset."""


def check_profile(data):
    """Validate optional profile metadata without changing legacy rulesets."""
    values = (data.get('profile_id'), data.get('profile_version'))
    if all(value is None for value in values):
        if 'policy_thresholds' in data:
            raise PolicyProfileError('Thresholds require a compliance profile')
        return
    if not all(isinstance(value, str) and value for value in values):
        raise PolicyProfileError('Profile ID and version must both be present')
    _check_header(data)
    _check_thresholds(data)
    if data.get('benchmark') is not None:
        _check_benchmark(data['benchmark'])
        _check_mappings(data.get('control_mappings'), data['rules'])


def _check_header(data):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,63}', data['profile_id']):
        raise PolicyProfileError('Invalid profile ID')
    if not re.fullmatch(r'[0-9]{4}\.[0-9]{1,2}\.[0-9]+', data['profile_version']):
        raise PolicyProfileError('Invalid profile version')
    if data.get('schema_version') != 1:
        raise PolicyProfileError('Unsupported policy profile schema version')
    if not isinstance(data.get('rules'), dict) or not data['rules']:
        raise PolicyProfileError('Profile must explicitly select rule definitions')


def _check_thresholds(data):
    if data['profile_id'] == COMPLIANCE_PROFILE_ID:
        try:
            validate_compliance_thresholds(data)
        except ValueError as exc:
            raise PolicyProfileError(str(exc)) from exc
    elif 'policy_thresholds' in data:
        raise PolicyProfileError('Policy thresholds are restricted to the compliance profile')


def _check_benchmark(benchmark):
    if (not isinstance(benchmark, dict)
            or benchmark.get('coverage') != 'partial'
            or not isinstance(benchmark.get('id'), str)
            or not re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}', str(benchmark.get('version')))):
        raise PolicyProfileError('Invalid partial benchmark metadata')


def _check_mappings(mappings, rules):
    if not isinstance(mappings, dict) or not mappings:
        raise PolicyProfileError('Benchmark crosswalk must declare mapped rules')
    for rule_name, entries in mappings.items():
        if rule_name not in rules or not isinstance(entries, list) or not entries:
            raise PolicyProfileError('Benchmark crosswalk references an undeclared rule')
        if not all(map(_is_candidate, entries)):
            raise PolicyProfileError('Unverified benchmark crosswalk entry')


def _is_candidate(entry):
    return (isinstance(entry, dict) and entry.get('coverage') == 'candidate'
            and bool(re.fullmatch(r'[0-9]+(?:\.[0-9]+)+', str(entry.get('control_id', '')))))


def policy_requirement_for(rule):
    if getattr(rule, "finding_category", None) != "policy_dependent":
        return None
    return getattr(rule, "policy_requirement", None)


def add_policy_fields(finding, rule, ruleset):
    """What a policy profile and a benchmark add to a finding. Without an explicit requirement it is only for review."""
    requirement = policy_requirement_for(rule)
    if requirement:
        policy_values = getattr(ruleset, 'policy_thresholds', {}) or {}
        explicit = (getattr(ruleset, 'profile_id', None) == COMPLIANCE_PROFILE_ID and requirement in policy_values
                    and rule.level in ('warning', 'danger'))
        finding.update(finding_category='policy_dependent', policy_requirement=requirement, severity_assigned=explicit)
        if explicit:
            finding['finding_disposition'] = 'POLICY_VIOLATION' if finding['flagged_items'] else 'POLICY_CHECK'
            finding['policy_threshold'] = policy_values[requirement]
        else:
            # A custom legacy ruleset cannot silently promote policy-dependent observations to warning/danger.
            finding.update(level='review', finding_disposition='REVIEW')
            if finding.get('assessment_status') != 'incomplete':
                finding['assessment_status'] = 'review'
    _add_profile(finding, rule, ruleset)


def _add_profile(finding, rule, ruleset):
    if getattr(ruleset, 'profile_id', None):
        finding['policy_profile'] = {'id': ruleset.profile_id, 'version': ruleset.profile_version}
    benchmark = getattr(ruleset, 'benchmark', None)
    entries = getattr(ruleset, 'control_mappings', {}).get(rule.filename, []) if benchmark else []
    if entries:
        finding['standard_mappings'] = [{
            'benchmark_id': benchmark['id'], 'benchmark_version': benchmark['version'], 'control_id': entry['control_id'],
            'coverage': 'candidate', 'compliance_verified': False} for entry in entries]
