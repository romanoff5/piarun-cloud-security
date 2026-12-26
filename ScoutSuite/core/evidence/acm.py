"""Evidence about certificates of ACM."""


def classify_acm_expiring_cert(cert):
    """In-use certificate expiry evidence: missing NotAfter is UNKNOWN."""
    if not isinstance(cert, dict):
        return 'unknown'
    usage = cert.get('InUseBy')
    if not isinstance(usage, list):
        return 'unknown'
    if not usage:
        return 'not_applicable'
    return {'expiring_soon': 'insecure', 'expired': 'insecure',
            'valid': 'secure'}.get(cert.get('expiry_status'), 'unknown')


def classify_acm_imported_renewal(cert):
    """Imported ACM certificates are not automatically renewed by ACM."""
    if not isinstance(cert, dict):
        return 'unknown'
    return {'review_due': 'insecure', 'not_due': 'secure',
            'not_applicable': 'not_applicable'}.get(
                cert.get('renewal_review_status'), 'unknown')


POLICIES = {
    'acm-expiry-45d-v1': classify_acm_expiring_cert,
    'acm-imported-renewal-90d-v1': classify_acm_imported_renewal,
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('arn', 'DomainName', 'SubjectAlternativeNames', 'expiry_status', 'renewal_review_status')
