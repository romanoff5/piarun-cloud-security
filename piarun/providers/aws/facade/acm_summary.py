"""What ListCertificates is asked for, and what it tells about a certificate."""

# Without these filters AWS lists only certificates with RSA keys of up to 2048 bits.
EVERY_CERTIFICATE = {
    'CertificateStatuses': [
        'PENDING_VALIDATION', 'ISSUED', 'INACTIVE', 'EXPIRED', 'VALIDATION_TIMED_OUT', 'REVOKED', 'FAILED'],
    'Includes': {'keyTypes': [
        'RSA_1024', 'RSA_2048', 'RSA_3072', 'RSA_4096', 'EC_prime256v1', 'EC_secp384r1', 'EC_secp521r1']}}


def known_from_the_list(summary):
    """A certificate as far as ListCertificates describes it, in the form of DescribeCertificate (X-45)."""
    certificate = {**summary, 'details_collection_status': 'failed'}
    names = certificate.pop('SubjectAlternativeNameSummaries', None)
    if summary.get('HasAdditionalSubjectAlternativeNames') is False and names is not None:
        certificate['SubjectAlternativeNames'] = names  # With a part of them, a host could look uncovered.
    for usages in ('KeyUsages', 'ExtendedKeyUsages'):
        if usages in summary:
            certificate[usages] = [{'Name': name} for name in summary[usages]]
    return certificate
