"""S3 buckets with their settings."""
from piarun.providers.aws import AWSFacadeUtils, IncompleteList, get_and_set_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.pagination import PaginationError
from piarun.providers.aws.facade.s3_bucket_policy import S3BucketPolicyFacade
from piarun.providers.aws.facade.s3_grants import S3GrantsFacade
from piarun.providers.aws.facade.s3_log_delivery import S3LogDeliveryFacade
from piarun.providers.aws.facade.s3_object_lock import S3ObjectLockFacade
from piarun.providers.aws.facade.s3_protection import S3ProtectionFacade
from piarun.providers.aws.facade.s3_settings import S3SettingsFacade
from piarun.providers.run_context import get_current_run_context


class S3Facade(S3SettingsFacade, S3GrantsFacade, S3BucketPolicyFacade, S3ProtectionFacade, S3ObjectLockFacade,
               S3LogDeliveryFacade):
    """`regions` are those that the user has chosen. `bucket_inventory_status` says whether `get_buckets` read the list."""

    def __init__(self, session=None):
        super().__init__(session)
        self.regions = []
        self.bucket_inventory_status = 'incomplete'

    async def get_buckets(self) -> list:
        """All buckets of the account. S3 has one list for all Regions."""
        self.bucket_inventory_status = 'incomplete'
        try:
            region, buckets = await self._best_list()
            if buckets:
                await self._add_settings(buckets, region)
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('s3', error, 'ListBuckets')
            report_failure(f'The buckets were not read: {type(error).__name__}: {error}')
            return IncompleteList()
        # Not earlier: if a step after the list raises, the answer is empty, and that must not look like an empty account.
        if not isinstance(buckets, IncompleteList):
            self.bucket_inventory_status = 'complete'
        return buckets

    async def _best_list(self):
        """(a Region, the buckets that it returned): the first whole list, or else the longest one, as an IncompleteList.

        A policy of the organization can refuse some Regions, and any page can fail.
        """
        candidates = self.regions or await run_concurrently(lambda: self.session.get_available_regions('s3'))
        reasons, longest = [], (None, IncompleteList())
        for candidate in candidates:
            client = AWSFacadeUtils.get_client('s3', self.session, candidate)
            if client is None:
                continue
            try:
                return candidate, await self._list_bucket_pages(client, record_failure=False)
            except PaginationError as error:
                reasons.append(f'{candidate}: {error.reason_code}')
                if len(error.items) > len(longest[1]):
                    longest = candidate, IncompleteList(error.items)
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('failed', 's3', 'ListBuckets')
        report_failure(f'No Region gave the whole list of buckets ({", ".join(reasons) or "none was asked"})')
        return longest

    async def _add_settings(self, buckets, answering_region):
        await get_and_set_concurrently([self._get_and_set_s3_bucket_location], buckets, region=answering_region)
        await get_and_set_concurrently([
            self._get_and_set_s3_bucket_logging, self._get_and_set_s3_bucket_versioning,
            self._get_and_set_s3_bucket_webhosting, self._get_and_set_s3_bucket_default_encryption,
            self._get_and_set_s3_acls, self._get_and_set_s3_bucket_policy, self._get_and_set_s3_bucket_tags,
            self._get_and_set_s3_bucket_block_public_access, self._get_and_set_s3_bucket_ownership,
            self._get_and_set_s3_bucket_policy_status], buckets)
        await get_and_set_concurrently([self._get_and_set_s3_bucket_object_lock], buckets)  # Needs the tags.
        for bucket in buckets:
            self._set_s3_bucket_secure_transport(bucket)  # Needs the policy.
        await self._set_log_deliveries(buckets)  # Needs the Region.
        await self._get_and_set_s3_bucket_creationdate(buckets)
