from ScoutSuite.core.console import print_exception
from ScoutSuite.bridge.aws_base import AWSBaseFacade, AWSFacadeUtils, IncompleteList, map_concurrently, run_concurrently


def _known_from_the_list(summary):
    """A certificate as far as ListCertificates describes it, in the form of DescribeCertificate (X-45)."""
    certificate = {**summary, 'details_collection_status': 'failed'}
    names = certificate.pop('SubjectAlternativeNameSummaries', None)
    if summary.get('HasAdditionalSubjectAlternativeNames') is False and names is not None:
        certificate['SubjectAlternativeNames'] = names  # With a part of them, a host could look uncovered.
    for usages in ('KeyUsages', 'ExtendedKeyUsages'):
        if usages in summary:
            certificate[usages] = [{'Name': name} for name in summary[usages]]
    return certificate


class AcmFacade(AWSBaseFacade):
    async def get_certificates(self, region):
        try:
            cert_list = await AWSFacadeUtils.get_all_pages(
                'acm', region, self.session, 'list_certificates', 'CertificateSummaryList',
                CertificateStatuses=[
                    'PENDING_VALIDATION', 'ISSUED', 'INACTIVE', 'EXPIRED',
                    'VALIDATION_TIMED_OUT', 'REVOKED', 'FAILED'
                ],
                Includes={'keyTypes': [
                    'RSA_1024', 'RSA_2048', 'RSA_3072', 'RSA_4096',
                    'EC_prime256v1', 'EC_secp384r1', 'EC_secp521r1'
                ]}
            )
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('acm', e, 'ListCertificates', region=region)
            print_exception(f'Failed to get acm certificates: {e}')
            return IncompleteList()
        else:
            return await map_concurrently(self._get_certificate, cert_list, region=region)

    async def _get_certificate(self, summary: dict, region: str):
        client = AWSFacadeUtils.get_client('acm', self.session, region)
        try:
            return await run_concurrently(lambda: client.describe_certificate(CertificateArn=summary['CertificateArn'])['Certificate'])
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('acm', e, 'DescribeCertificate', region=region)
            print_exception(f'Failed to describe acm certificate: {e}')
            return _known_from_the_list(summary)
