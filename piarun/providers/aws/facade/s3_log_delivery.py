"""Access logs of buckets that CloudWatch Logs delivers. S3 itself names only a target bucket.

https://docs.aws.amazon.com/AmazonS3/latest/userguide/sal-cw-enabling.html
"""
from piarun.providers.aws import AWSFacadeUtils, get_and_set_concurrently
from piarun.providers.aws.facade.details import failure_reported
from piarun.providers.aws.facade.listings import every_page
from piarun.providers.aws.facade.s3_catalog import S3CatalogFacade

LOG_TYPE = 'S3_SERVER_ACCESS_LOGS'


def delivered(sources: list, deliveries: list) -> dict:
    """{name of a bucket: ARNs of the delivery destinations that get its access logs}

    A source without a delivery sends nothing. AWS sets a source to INACTIVE if its bucket was deleted.
    """
    found = {}
    for source in sources:
        if source.get('logType') != LOG_TYPE or source.get('status') == 'INACTIVE':
            continue
        for arn in source.get('resourceArns', ()):
            found.setdefault(arn.rpartition(':::')[2], set()).update(
                delivery['deliveryDestinationArn'] for delivery in deliveries
                if delivery.get('deliverySourceName') == source['name'])
    return found


class S3LogDeliveryFacade(S3CatalogFacade):
    async def _set_log_deliveries(self, buckets: list) -> None:
        """Ask once for each Region with buckets. log_delivery_status: configured, none, or unknown after a failure."""
        by_region = {}
        for bucket in buckets:
            bucket.update(log_delivery_status='unknown', log_delivery_destinations=[])
            if bucket.get('region'):
                by_region.setdefault(bucket['region'], []).append(bucket)
        await get_and_set_concurrently([self._set_log_deliveries_in], by_region.items())

    async def _set_log_deliveries_in(self, region_and_buckets) -> None:
        region, buckets = region_and_buckets
        client = AWSFacadeUtils.get_client('logs', self.session, region)
        with failure_reported(f'the log deliveries of S3 in {region}'):
            sources = await every_page(client, 'describe_delivery_sources', 'deliverySources')
            deliveries = []
            if any(source.get('logType') == LOG_TYPE for source in sources):
                deliveries = await every_page(client, 'describe_deliveries', 'deliveries')
            found = delivered(sources, deliveries)
            for bucket in buckets:
                destinations = sorted(found.get(bucket['Name'], ()))
                bucket.update(log_delivery_status='configured' if destinations else 'none',
                              log_delivery_destinations=destinations)
