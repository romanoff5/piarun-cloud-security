"""How a bucket and the account protect objects: encryption, public access block, ownership and the verdict of AWS on the policy."""
from botocore.exceptions import ClientError

from piarun.providers.aws import AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.facade.s3_catalog import S3CatalogFacade


def _control_region(session) -> str:
    """The Region that answers for the account, in the partition of the credentials."""
    used = getattr(session, 'region_name', None) or ''
    if used.startswith('cn-'):
        return 'cn-north-1'
    return 'us-gov-west-1' if used.startswith('us-gov-') else 'us-east-1'


class S3ProtectionFacade(S3CatalogFacade):
    async def _get_and_set_s3_bucket_default_encryption(self, bucket: dict):
        """S3 guarantees SSE-S3 baseline for new writes since January 2023."""
        bucket.update(default_encryption_enabled=None, default_encryption_algorithm=None, default_encryption_key=None,
                      encryption_evidence='unverified')
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        if client is None:
            self._record_context_issue('BucketEncryption')
            return
        try:
            config = await run_concurrently(
                lambda: client.get_bucket_encryption(Bucket=bucket['Name'])
            )
            rules = (config.get('ServerSideEncryptionConfiguration') or {}).get('Rules')
            if not isinstance(rules, list) or len(rules) != 1:
                raise ValueError('MalformedEncryptionConfiguration')
            default = rules[0].get('ApplyServerSideEncryptionByDefault')
            if not isinstance(default, dict):
                raise ValueError('MalformedEncryptionConfiguration')
            algorithm = default.get('SSEAlgorithm')
            if algorithm not in ('AES256', 'aws:kms', 'aws:kms:dsse'):
                raise ValueError('UnknownEncryptionAlgorithm')
            bucket['default_encryption_enabled'] = True
            bucket['default_encryption_algorithm'] = algorithm
            bucket['default_encryption_key'] = default.get('KMSMasterKeyID')
            bucket['encryption_evidence'] = 'api'
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code == 'ServerSideEncryptionConfigurationNotFoundError':
                # This is no longer evidence of an unencrypted bucket.
                # It describes new writes, not historical object encryption.
                bucket['default_encryption_enabled'] = True
                bucket['default_encryption_algorithm'] = 'AES256'
                bucket['encryption_evidence'] = 'aws_baseline'
            else:
                self._record_context_issue('BucketEncryption')
                report_failure('Unable to verify S3 bucket encryption')
        except Exception:
            self._record_context_issue('BucketEncryption')
            report_failure('Malformed or unavailable S3 encryption configuration')

    @staticmethod
    def _absent_access_block():
        return {
            'BlockPublicAcls': False, 'IgnorePublicAcls': False,
            'BlockPublicPolicy': False, 'RestrictPublicBuckets': False
        }

    async def _get_and_set_s3_bucket_block_public_access(self, bucket: dict):
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        bucket['public_access_block_configuration'] = None
        if client is None:
            self._record_context_issue('BucketPublicAccessBlock')
            return
        try:
            result = await run_concurrently(
                lambda: client.get_public_access_block(Bucket=bucket['Name'])
            )
            bucket['public_access_block_configuration'] = result[
                'PublicAccessBlockConfiguration']
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code == 'NoSuchPublicAccessBlockConfiguration':
                bucket['public_access_block_configuration'] = self._absent_access_block()
            else:
                self._record_context_issue('BucketPublicAccessBlock')
                report_failure('Unable to verify S3 bucket public-access settings')
        except Exception:
            self._record_context_issue('BucketPublicAccessBlock')
            report_failure('Unable to verify S3 bucket public-access settings')

    async def _get_and_set_s3_bucket_ownership(self, bucket: {}):
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        bucket['object_ownership'] = None
        if client is None:
            self._record_context_issue('BucketOwnership')
            return
        try:
            response = await run_concurrently(
                lambda: client.get_bucket_ownership_controls(Bucket=bucket['Name'])
            )
            rules = (response.get('OwnershipControls') or {}).get('Rules', [])
            values = [rule.get('ObjectOwnership') for rule in rules if isinstance(rule, dict)]
            bucket['object_ownership'] = values[0] if len(values) == 1 else None
        except ClientError as error:
            if error.response.get('Error', {}).get('Code') != 'OwnershipControlsNotFoundError':
                self._record_context_issue('BucketOwnership')
                report_failure('Unable to retrieve S3 object ownership configuration')
        except Exception:
            self._record_context_issue('BucketOwnership')
            report_failure('Unable to retrieve S3 object ownership configuration')

    async def _get_and_set_s3_bucket_policy_status(self, bucket: {}):
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        bucket['policy_is_public'] = None
        if client is None:
            self._record_context_issue('BucketPolicyStatus')
            return
        try:
            response = await run_concurrently(
                lambda: client.get_bucket_policy_status(Bucket=bucket['Name'])
            )
            value = (response.get('PolicyStatus') or {}).get('IsPublic')
            if not isinstance(value, bool):
                self._record_context_issue('BucketPolicyStatus')
            else:
                bucket['policy_is_public'] = value
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code == 'NoSuchBucketPolicy':
                bucket['policy_is_public'] = False
            else:
                self._record_context_issue('BucketPolicyStatus')
                report_failure('Unable to verify S3 bucket policy exposure')
        except Exception:
            self._record_context_issue('BucketPolicyStatus')
            report_failure('Unable to verify S3 bucket policy exposure')

    def get_s3_public_access_block(self, account_id):
        # The S3 Control endpoint must belong to the credentials' partition.
        client = AWSFacadeUtils.get_client('s3control', self.session, _control_region(self.session))
        if client is None:
            self._record_context_issue('AccountPublicAccessBlock')
            return None
        try:
            result = client.get_public_access_block(AccountId=account_id)
            return result['PublicAccessBlockConfiguration']
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code == 'NoSuchPublicAccessBlockConfiguration':
                return self._absent_access_block()
            self._record_context_issue('AccountPublicAccessBlock')
            report_failure('Unable to verify S3 account public-access settings')
            return None
        except Exception:
            self._record_context_issue('AccountPublicAccessBlock')
            report_failure('Unable to verify S3 account public-access settings')
            return None
