"""P5-B: bounded claims and evidence-quality metadata for Scout findings.

A high-confidence AWS configuration observation is NOT proof of effective IAM
authorization, Internet reachability, notification delivery or RTO/RPO.
Only explicitly classified evidence policies can receive an assessed confidence.
This metadata is additive; it never changes finding IDs, severity or rule results.
"""
from ScoutSuite.core.evidence.owners import CLAIMS


def _policies_that_claim(kind):
    return frozenset(policy for policy, claim in CLAIMS.items() if claim == kind)


# The owner of a policy says what it claims. These names stay for whoever imports them.
ATTACK_PATH_POLICIES = _policies_that_claim('POTENTIAL_ATTACK_PATH')
POTENTIAL_EXPOSURE_POLICIES = _policies_that_claim('POTENTIAL_NETWORK_EXPOSURE')
TLS_POLICIES = _policies_that_claim('VISIBLE_HOSTNAME_CORRELATION')
MONITORING_POLICIES = _policies_that_claim('LOCAL_MONITORING_CONFIGURATION')
RECOVERY_POLICIES = _policies_that_claim('BACKUP_RESTORE_OBSERVATION')


def _claim_kind(policy, finding):
    if finding.get('finding_category') == 'policy_dependent':
        return 'POLICY_REVIEW'
    if not policy:
        return 'UNCLASSIFIED_LEGACY_RULE'
    return CLAIMS.get(policy, 'OBSERVED_CONFIGURATION')


def build_finding_confidence(rule, finding):
    """Attach defensible epistemic claims; never infer PASS from missing data."""
    summary = finding.get('evaluation_summary')
    policy = getattr(rule, 'evidence_policy', None)
    kind = _claim_kind(policy, finding)
    incomplete = finding.get('assessment_status') == 'incomplete'
    flagged = finding.get('flagged_items', 0)
    counts = summary.get('counts') if isinstance(summary, dict) else None
    has_evidence = (isinstance(counts, dict)
                    and all(type(counts.get(k)) is int and counts[k] >= 0
                            for k in ('secure', 'insecure', 'unknown', 'not_applicable')))
    bad = counts['insecure'] if has_evidence else 0
    unknown = counts['unknown'] if has_evidence else 0
    quality = ('UNAVAILABLE' if not has_evidence else
               'PARTIAL' if unknown or incomplete else 'COMPLETE')
    codes = []
    verification, confidence = 'UNKNOWN', 'UNKNOWN'
    if not has_evidence:
        codes.append('NO_VERSIONED_EVIDENCE_POLICY')
    elif unknown or incomplete:
        codes.append('INCOMPLETE_ASSESSMENT_SCOPE')
    if has_evidence and flagged and not bad:
        codes.append('RULE_EVIDENCE_DISAGREEMENT')
    elif has_evidence and bad and not flagged:
        codes.append('RULE_EVIDENCE_DISAGREEMENT')
    elif has_evidence and flagged and bad:
        if kind in ('POTENTIAL_ATTACK_PATH', 'POTENTIAL_NETWORK_EXPOSURE'):
            verification, confidence = 'POTENTIAL', 'MEDIUM'
            codes.append('INVENTORY_CORRELATION_NOT_EXPLOIT_VERIFICATION')
        elif kind in ('BACKUP_RESTORE_OBSERVATION', 'VISIBLE_HOSTNAME_CORRELATION'):
            verification, confidence = 'OBSERVED_PARTIAL_SCOPE', 'MEDIUM'
            codes.append('OBSERVATION_DOES_NOT_VERIFY_OBJECTIVE')
        elif kind == 'RESOURCE_POLICY_REVIEW':
            verification, confidence = 'REVIEW', 'LOW'
            codes.append('INVOKE_GRANT_IS_NOT_ROLE_ESCALATION')
        elif kind == 'POLICY_REVIEW':
            verification = ('POLICY_VIOLATION' if finding.get('severity_assigned')
                            else 'REVIEW')
            confidence = 'HIGH' if quality == 'COMPLETE' else 'MEDIUM'
            codes.append('ORG_POLICY_REQUIRED_FOR_SEVERITY')
        else:
            verification = 'CONFIRMED_CONFIGURATION'
            confidence = 'HIGH' if quality == 'COMPLETE' else 'MEDIUM'
            codes.append('DIRECT_CLASSIFIED_CONFIGURATION')
    elif has_evidence and not flagged and not bad:
        if unknown or incomplete:
            codes.append('UNKNOWN_NOT_PASS')
        elif counts['secure'] + counts['not_applicable'] == 0:
            verification, confidence = 'NOT_APPLICABLE', 'HIGH'
            codes.append('EMPTY_OR_INAPPLICABLE_SCOPE')
        else:
            verification, confidence = 'NO_MATCH_OBSERVED', 'HIGH'
            codes.append('RULE_SCOPE_ONLY_NOT_COMPLIANCE')
    # A mismatch between rule-engine findings and independently classified
    # evidence invalidates the aggregate verification claim, even if one
    # observed insecure resource happens to be real. Preserve details, but
    # never assign arbitrary MEDIUM/HIGH confidence to inconsistent totals.
    if has_evidence and flagged != bad:
        if 'RULE_EVIDENCE_COUNT_DIFFERENCE' not in codes:
            codes.append('RULE_EVIDENCE_COUNT_DIFFERENCE')
        verification, confidence, quality = 'UNKNOWN', 'UNKNOWN', 'PARTIAL'

    result = {
        'schema_version': 1,
        'claim_type': kind,
        'verification_status': verification,
        'confidence': confidence,
        'evidence_quality': quality,
        'reason_codes': codes,
        'evidence_reference': 'evaluation_summary.observations',
        'effective_permission_verified': False,
        'external_reachability_verified': False,
        'compliance_verified': False,
    }
    if kind == 'POTENTIAL_ATTACK_PATH':
        result['iam_simulator_status'] = 'NOT_RUN'
        result['attack_execution_verified'] = False
    if kind == 'POTENTIAL_NETWORK_EXPOSURE':
        result['network_path_checks'] = {
            'routing': 'UNVERIFIED', 'nacl': 'UNVERIFIED',
            'host_firewall': 'UNVERIFIED', 'listener': 'UNVERIFIED',
        }
    if kind == 'LOCAL_MONITORING_CONFIGURATION':
        result['monitoring_assurance'] = {
            'local_cloudwatch': 'MISSING' if bad and flagged else 'UNKNOWN',
            'external_siem': 'EXTERNAL_UNVERIFIED',
            'end_to_end_delivery': 'EXTERNAL_UNVERIFIED',
            'verified_configured': False,
        }
    if kind == 'BACKUP_RESTORE_OBSERVATION':
        result['recovery_assurance'] = {
            'backup_coverage': 'OBSERVATION_ONLY',
            'restore_execution': 'OBSERVATION_ONLY',
            'application_validation': 'UNKNOWN',
            'rpo_evidence': 'UNKNOWN',
            'rto_evidence': 'UNKNOWN',
        }
    if kind == 'VISIBLE_HOSTNAME_CORRELATION':
        result['hostname_assurance'] = {
            'source_scope': 'VISIBLE_ROUTE53_ALIAS_AND_ACM_ONLY',
            'production_hostname_census': 'UNVERIFIED',
            'sni_handshake': 'UNVERIFIED',
        }
    return result
