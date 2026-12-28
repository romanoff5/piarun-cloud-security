"""ACM certificates with their description."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, map_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.acm_summary import EVERY_CERTIFICATE, known_from_the_list
from piarun.providers.aws.facade.ec2_lists import list_or_gap


class AcmFacade(AWSBaseFacade):
    async def get_certificates(self, region: str) -> list:
        """The certificates in the order of AWS. One without its description has `details_collection_status`."""
        reading = AWSFacadeUtils.get_all_pages(
            'acm', region, self.session, 'list_certificates', 'CertificateSummaryList', **EVERY_CERTIFICATE)
        summaries = await list_or_gap(reading, region, 'list_certificates', 'acm')
        certificates = await map_concurrently(self._get_certificate, summaries, region=region)
        return type(summaries)(certificates)  # An IncompleteList stays one.

    async def _get_certificate(self, summary, region):
        try:
            client = AWSFacadeUtils.get_client('acm', self.session, region)
            answer = await run_concurrently(
                lambda: client.describe_certificate(CertificateArn=summary['CertificateArn']))
            return answer['Certificate']
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('acm', error, 'DescribeCertificate', region)
            report_failure(f'Failed to read the certificate {summary.get("CertificateArn")}: {type(error).__name__}: {error}')
            return known_from_the_list(summary)
