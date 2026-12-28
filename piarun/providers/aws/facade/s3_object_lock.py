"""The tags of a bucket, and Object Lock for the buckets that their tags mark as critical."""
from botocore.exceptions import ClientError

from piarun.providers.aws import AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.facade.s3_catalog import S3CatalogFacade


def _enabled_configuration(response) -> dict:
    """The configuration of a bucket with Object Lock. A form that AWS does not document is a ValueError."""
    config = response.get('ObjectLockConfiguration') if isinstance(response, dict) else None
    if not isinstance(config, dict):
        raise ValueError('MalformedObjectLockConfiguration')
    if config.get('ObjectLockEnabled') != 'Enabled':
        raise ValueError('UnexpectedObjectLockEnabled')
    return config


def _default_retention(rule) -> dict:
    """The fields of a bucket that a rule of Object Lock fills."""
    if rule is None or isinstance(rule, dict) and rule.get('DefaultRetention') is None:
        return {'object_lock_default_retention_status': 'missing'}
    retention = rule.get('DefaultRetention') if isinstance(rule, dict) else None
    if not isinstance(retention, dict):
        raise ValueError('MalformedObjectLockRetention')
    mode, periods = retention.get('Mode'), [retention.get('Days'), retention.get('Years')]
    if mode not in ('GOVERNANCE', 'COMPLIANCE') or sum(type(x) is int and x > 0 for x in periods) != 1:
        raise ValueError('MalformedObjectLockRetention')
    return {'object_lock_default_retention_status': 'configured', 'object_lock_default_mode': mode,
            'object_lock_default_days': retention.get('Days') or retention.get('Years') * 365}


class S3ObjectLockFacade(S3CatalogFacade):
    async def _get_and_set_s3_bucket_tags(self, bucket: {}):
        # A denied GetBucketTagging is not evidence of an untagged bucket.
        bucket['tags'] = None
        bucket['tag_collection_status'] = 'unknown'
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        if client is None:
            self._record_context_issue('BucketTagsClientUnavailable')
            return
        try:
            response = await run_concurrently(
                lambda: client.get_bucket_tagging(Bucket=bucket['Name']))
            rows = response.get('TagSet') if isinstance(response, dict) else None
            if not isinstance(rows, list) or any(
                    not isinstance(t, dict) or not isinstance(t.get('Key'), str)
                    or not isinstance(t.get('Value'), str) for t in rows):
                raise ValueError('MalformedBucketTags')
            bucket['tags'] = {tag['Key']: tag['Value'] for tag in rows}
            bucket['tag_collection_status'] = 'complete'
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code == 'NoSuchTagSet':
                bucket['tags'] = {}
                bucket['tag_collection_status'] = 'complete'
            else:
                self._record_context_issue('BucketTagsUnavailable')
                report_failure('Cannot verify S3 bucket tags (' + str(code) + ')')
        except Exception as error:
            self._record_context_issue('BucketTagsUnavailable')
            report_failure('Cannot verify S3 bucket tags: ' + type(error).__name__)

    @staticmethod
    def _object_lock_requirement(bucket):
        if bucket.get('tag_collection_status') != 'complete':
            return 'unknown'
        tags = bucket.get('tags')
        if not isinstance(tags, dict):
            return 'unknown'
        # Explicit opt-in only. Do not guess criticality from bucket names.
        for key in ('ObjectLockRequired', 'security:object-lock-required'):
            value = tags.get(key)
            if isinstance(value, str) and value.strip().lower() in ('true', '1', 'yes'):
                return 'required'
        return 'not_applicable'

    async def _get_and_set_s3_bucket_object_lock(self, bucket: {}):
        bucket['object_lock_requirement'] = self._object_lock_requirement(bucket)
        bucket['object_lock_status'] = 'unknown'
        bucket['object_lock_default_retention_status'] = 'unknown'
        bucket['object_lock_default_mode'] = None
        bucket['object_lock_default_days'] = None
        if bucket['object_lock_requirement'] == 'not_applicable':
            bucket['object_lock_status'] = 'not_applicable'
            bucket['object_lock_default_retention_status'] = 'not_applicable'
            return
        if bucket['object_lock_requirement'] != 'required':
            return
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        if client is None:
            self._record_context_issue('ObjectLockClientUnavailable')
            return
        try:
            response = await run_concurrently(
                lambda: client.get_object_lock_configuration(Bucket=bucket['Name']))
            config = _enabled_configuration(response)
            bucket['object_lock_status'] = 'enabled'
            bucket.update(_default_retention(config.get('Rule')))
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code in ('ObjectLockConfigurationNotFoundError',
                        'NoSuchObjectLockConfiguration'):
                bucket['object_lock_status'] = 'absent'
                bucket['object_lock_default_retention_status'] = 'not_applicable'
            else:
                self._record_context_issue('ObjectLockUnavailable')
                report_failure('Cannot verify S3 Object Lock (' + str(code) + ')')
        except Exception as error:
            self._record_context_issue('ObjectLockUnavailable')
            report_failure('Cannot verify S3 Object Lock: ' + type(error).__name__)
