"""Evidence about policies of Classic Load Balancers."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _classic_elb_catalog():
    path = (Path(__file__).resolve().parents[2] / 'providers/aws/rules/catalogs'
            / 'classic-elb-tls-2026-11.json')
    catalog = json.loads(path.read_text(encoding='utf-8'))
    secure = catalog.get('allows_tls_1_2_or_newer_only', [])
    old = catalog.get('allows_tls_before_1_2', [])
    if (catalog.get('schema_version') != 1 or not secure or not old
            or set(secure) & set(old)):
        raise ValueError('Invalid Classic ELB TLS catalog')
    return frozenset(secure), frozenset(old)


def classify_classic_elb_policy(policy):
    """Prefer real SSL policy attributes; never reuse ALB policy allowlists."""
    if not isinstance(policy, dict):
        return 'unknown'
    kind = policy.get('PolicyTypeName')
    if kind is not None and kind != 'SSLNegotiationPolicyType':
        return 'not_applicable'
    attrs = policy.get('PolicyAttributeDescriptions')
    if not isinstance(attrs, list):
        return 'unknown'
    attributes = {}
    for item in attrs:
        if isinstance(item, dict) and isinstance(item.get('AttributeName'), str):
            attributes[item['AttributeName']] = item.get('AttributeValue')
    reference = attributes.get('Reference-Security-Policy')
    # Use the policy's own name only for the documented predefined policies.
    name = reference or policy.get('PolicyName') or policy.get('name')
    secure, old = _classic_elb_catalog()
    if name in secure:
        return 'secure'
    if name in old:
        return 'insecure'
    if reference:
        return 'unknown'
    legacy = ('Protocol-SSLv3', 'Protocol-TLSv1', 'Protocol-TLSv1.1')
    if any(attributes.get(protocol) == 'true' for protocol in legacy):
        return 'insecure'
    if (all(attributes.get(protocol) == 'false' for protocol in legacy)
            and attributes.get('Protocol-TLSv1.2') == 'true'):
        return 'secure'
    return 'unknown'


POLICIES = {
    'classic-elb-tls-v1': classify_classic_elb_policy,
}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'classic-elb-tls-v1': 'reference_security_policy',
}
