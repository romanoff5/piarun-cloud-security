"""Evidence about Application Load Balancers and their listeners."""
import json
from functools import lru_cache
from pathlib import Path

from ScoutSuite.core.evidence.states import _classify_p3b


@lru_cache(maxsize=1)
def _alb_tls_catalog():
    path = (Path(__file__).resolve().parents[3] / 'piarun/providers/aws/rules/catalogs'
            / 'alb-tls-2026-11.json')
    catalog = json.loads(path.read_text(encoding='utf-8'))
    if catalog.get('schema_version') != 1 or not catalog.get('catalog_version'):
        raise ValueError('Unsupported ALB TLS protocol catalog')
    secure = catalog.get('allows_tls_1_2_or_newer_only', [])
    legacy = catalog.get('allows_tls_before_1_2', [])
    if (not secure or not legacy or set(secure) & set(legacy)
            or len(set(secure)) != len(secure)
            or len(set(legacy)) != len(legacy)):
        raise ValueError('Invalid ALB TLS protocol catalog')
    return frozenset(secure), frozenset(legacy)


def classify_alb_listener_tls(listener):
    """Evaluate protocol floor only, not cipher strength or FIPS compliance."""
    if not isinstance(listener, dict):
        return 'unknown'
    protocol = listener.get('Protocol')
    if protocol in ('HTTP', 'TCP', 'UDP', 'TCP_UDP'):
        return 'not_applicable'
    if protocol not in ('HTTPS', 'TLS'):
        return 'unknown'
    policy = listener.get('SslPolicy')
    if not isinstance(policy, str) or not policy:
        return 'unknown'
    secure, legacy = _alb_tls_catalog()
    if policy in secure:
        return 'secure'
    if policy in legacy:
        return 'insecure'
    return 'unknown'


def classify_alb_waf_protection(lb):
    """Internet-facing ALB reachable from the whole internet with no AWS WAF web ACL."""
    if not isinstance(lb, dict):
        return 'unknown'
    return {'open_without_waf': 'insecure', 'aws_waf': 'secure', 'external_waf_likely': 'secure',
            'restricted_origin': 'secure', 'not_internet_facing': 'not_applicable',
            'not_applicable': 'not_applicable'}.get(lb.get('waf_protection_status'), 'unknown')


def classify_p3b_backend_bypass(resource):
    return _classify_p3b(resource, 'backend_bypass_status',
                         'potential_bypass', 'no_direct_backend_path')


def classify_p3b_hostname_cert(resource):
    return _classify_p3b(resource, 'https_hostname_coverage_status',
                         'mismatch', 'covered')


def classify_p3d_alb_mismatch(resource):
    return _classify_p3b(resource, 'p3d_health_mismatch_status',
                         'response_mismatch', 'not_observed')


def classify_p3d_other_unhealthy(resource):
    return _classify_p3b(resource, 'p3d_unhealthy_status',
                         'other_unhealthy', 'not_observed')


POLICIES = {
    'p3d-alb-health-mismatch-v1': classify_p3d_alb_mismatch,
    'p3d-alb-other-unhealthy-v1': classify_p3d_other_unhealthy,
    'p3b-alb-backend-bypass-v1': classify_p3b_backend_bypass,
    'p3b-alb-hostname-cert-v1': classify_p3b_hostname_cert,
    'alb-waf-protection-v1': classify_alb_waf_protection,
    'alb-listener-tls-v1': classify_alb_listener_tls,
}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'alb-listener-tls-v1': 'SslPolicy',
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p3b-alb-backend-bypass-v1': 'POTENTIAL_NETWORK_EXPOSURE',
    'p3b-alb-hostname-cert-v1': 'VISIBLE_HOSTNAME_CORRELATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('backend_bypass_status', 'https_hostname_coverage_status', 'https_hostnames_checked',
         'https_hostname_mismatches')
