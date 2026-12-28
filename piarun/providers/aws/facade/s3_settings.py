"""Region, access logs, versioning and website of a bucket."""
from piarun.providers.aws import AWSFacadeUtils, run_concurrently
from piarun.providers.aws.facade.details import failure_reported, report_unless_gone
from piarun.providers.aws.facade.s3_catalog import S3CatalogFacade

GONE = ('NoSuchBucket', 'InvalidToken')
# S3 gives no name for its first Region, and an old one for its second.
UNUSUAL_REGIONS = {None: 'us-east-1', '': 'us-east-1', 'EU': 'eu-west-1'}


class S3SettingsFacade(S3CatalogFacade):
    """Each method asks AWS once and sets fields of the bucket. After a failure they say that nothing is known."""

    def _client_in(self, region):
        return AWSFacadeUtils.get_client('s3', self.session, region)

    async def _get_and_set_s3_bucket_location(self, bucket: dict, region: str):
        """region: one that answers. The Region of the bucket is not known yet."""
        bucket['region'] = None
        client = self._client_in(region)
        with failure_reported(f'the Region of the bucket {bucket["Name"]}', *GONE):
            answer = await run_concurrently(lambda: client.get_bucket_location(Bucket=bucket['Name']))
            place = answer.get('LocationConstraint')
            bucket['region'] = UNUSUAL_REGIONS.get(place, place)

    async def _get_and_set_s3_bucket_logging(self, bucket: dict):
        bucket['logging'] = 'Unknown'
        client = self._client_in(bucket.get('region'))
        with failure_reported(f'the access logs of the bucket {bucket["Name"]}', *GONE):
            answer = await run_concurrently(lambda: client.get_bucket_logging(Bucket=bucket['Name']))
            target = answer.get('LoggingEnabled')
            bucket['logging'] = f'{target["TargetBucket"]}/{target["TargetPrefix"]}' if target else 'Disabled'

    async def _get_and_set_s3_bucket_versioning(self, bucket: dict):
        bucket.update(versioning_status_enabled=None, version_mfa_delete_enabled=None)
        client = self._client_in(bucket.get('region'))
        with failure_reported(f'the versioning of the bucket {bucket["Name"]}', *GONE):
            answer = await run_concurrently(lambda: client.get_bucket_versioning(Bucket=bucket['Name']))
            bucket.update(versioning_status_enabled=answer.get('Status') == 'Enabled',
                          version_mfa_delete_enabled=answer.get('MFADelete') == 'Enabled')

    async def _get_and_set_s3_bucket_webhosting(self, bucket: dict):
        """After a failure the field is missing."""
        client = self._client_in(bucket.get('region'))
        try:
            answer = await run_concurrently(lambda: client.get_bucket_website(Bucket=bucket['Name']))
            bucket['web_hosting_enabled'] = 'IndexDocument' in answer
        except Exception as error:
            if 'NoSuchWebsiteConfiguration' in str(error):
                bucket['web_hosting_enabled'] = False
            else:
                report_unless_gone(f'the website of the bucket {bucket["Name"]}', error, *GONE)
