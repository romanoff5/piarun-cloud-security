"""Distributions of CloudFront, which has no Region."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure
from piarun.providers.aws.facade.pagination import collect_token_pages, PaginationError


class CloudFrontFacade(AWSBaseFacade):
    async def get_distributions(self):
        """Every distribution of the account, or those that were read before a failure."""
        cloudfront_client = AWSFacadeUtils.get_client('cloudfront', self.session)
        if cloudfront_client is None:
            return []
        try:
            return await collect_token_pages(
                cloudfront_client.list_distributions,
                items_path=('DistributionList', 'Items'),
                input_token='Marker',
                output_token=('DistributionList', 'NextMarker'),
                truncated_path=('DistributionList', 'IsTruncated'),
                first_kwargs={'MaxItems': '100'},
                scope='cloudfront'
            )
        except PaginationError as error:
            report_failure(
                'Unable to retrieve complete CloudFront distribution list '
                f'({error.reason_code})'
            )
            return error.items
