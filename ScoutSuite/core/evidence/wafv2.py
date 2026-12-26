"""Evidence about web ACLs of AWS WAF."""


def classify_waf_explicit_rate(web_acl):
    """Only explicitly configured ACL rules; other mitigations are not assessed."""
    if not isinstance(web_acl, dict):
        return 'unknown'
    # A Count-only rate rule has no enforcing effect.
    return {'present': 'secure', 'not_present': 'insecure',
            'count_only': 'insecure'}.get(
        web_acl.get('explicit_rate_based_rule_status'), 'unknown')


def classify_wafv2_association(web_acl):
    """Unknown API/resource coverage must never imply an unused Web ACL."""
    if not isinstance(web_acl, dict):
        return 'unknown'
    status = web_acl.get('association_status')
    resources = web_acl.get('associated_resources')
    if not isinstance(resources, list):
        return 'unknown'
    if status == 'associated' and resources:
        return 'secure'
    if (status == 'unused_candidate' and not resources
            and web_acl.get('association_scope_complete') is True):
        return 'insecure'
    return 'unknown'


def classify_wafv2_empty_allow(web_acl):
    """A verified empty, non-FMS Web ACL with ALLOW default cannot filter."""
    if not isinstance(web_acl, dict):
        return 'unknown'
    action = web_acl.get('default_action')
    count = web_acl.get('rule_count')
    managed = web_acl.get('managed_by_firewall_manager')
    before = web_acl.get('firewall_manager_pre_rules_count')
    after = web_acl.get('firewall_manager_post_rules_count')
    if action not in ('ALLOW', 'BLOCK') or not isinstance(count, int) or count < 0:
        return 'unknown'
    if managed is True or (before not in (None, 0)) or (after not in (None, 0)):
        return 'unknown'
    if managed is not False:
        return 'unknown'
    if action == 'ALLOW' and count == 0:
        return 'insecure'
    return 'secure'


POLICIES = {
    'wafv2-explicit-rate-v1': classify_waf_explicit_rate,
    'wafv2-empty-allow-v1': classify_wafv2_empty_allow,
    'wafv2-association-v1': classify_wafv2_association,
}
