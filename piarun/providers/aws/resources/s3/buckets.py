"""The S3 buckets of the account."""
from piarun.providers.aws import format_arn, get_non_provider_id
from piarun.providers.aws.resources.listed import ListedResources, renamed


class Buckets(ListedResources):
    async def fetch_all(self):
        await self._keep(self.facade.s3.get_buckets(), self._parse_bucket)

    def _parse_bucket(self, raw_bucket):
        bucket = renamed(raw_bucket, name='Name')
        name = bucket['name']
        bucket['id'] = get_non_provider_id(name)
        bucket['CreationDate'] = str(raw_bucket.get('CreationDate'))
        bucket['arn'] = format_arn(self.facade.partition, 's3', '', '', f'{name}/*')
        return bucket['id'], bucket
