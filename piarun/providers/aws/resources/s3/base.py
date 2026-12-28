"""S3: the buckets of the account, and what protects all of them."""
from piarun.providers.aws import AWSCompositeResources, run_concurrently
from piarun.providers.aws.resources.s3.buckets import Buckets
from piarun.providers.aws.resources.s3.effective_access import add_effective_access


class S3(AWSCompositeResources):
    _children = [(Buckets, 'buckets')]
    service = 's3'

    async def fetch_all(self, regions=None, excluded_regions=None, partition_name='aws', **_):
        facade = self.facade.s3
        facade.regions = regions
        # This method blocks, and other services are read at the same time.
        self['public_access_block_configuration'] = await run_concurrently(
            lambda: facade.get_s3_public_access_block(self.facade.owner_id))
        await self._fetch_children(self)
        self['bucket_inventory_status'] = getattr(facade, 'bucket_inventory_status', 'unknown')
        self['advanced'] = await self.facade.s3_advanced.collect(
            self.facade, regions=regions, excluded_regions=excluded_regions, partition_name=partition_name)

    async def finalize(self):
        """What the settings of the account and of each bucket mean together."""
        add_effective_access(self.get('public_access_block_configuration'), (self.get('buckets') or {}).values())
