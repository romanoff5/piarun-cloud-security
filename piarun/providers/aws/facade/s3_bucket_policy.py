"""The policy of a bucket, and whether it refuses requests without TLS."""
import json

from botocore.exceptions import ClientError

from piarun.providers.aws import AWSFacadeUtils, normalize_policy_statements, report_failure, run_concurrently
from piarun.providers.aws.facade.s3_catalog import S3CatalogFacade


class S3BucketPolicyFacade(S3CatalogFacade):
    async def _get_and_set_s3_bucket_policy(self, bucket: dict):
        bucket['policy_collection_status'] = 'failed'
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        if client is None:
            self._record_context_issue('BucketPolicy')
            return
        try:
            response = await run_concurrently(
                lambda: client.get_bucket_policy(Bucket=bucket['Name'])
            )
            policy = json.loads(response['Policy'])
            if not isinstance(policy, dict) or 'Statement' not in policy:
                raise ValueError('MalformedBucketPolicy')
            bucket['policy'] = normalize_policy_statements(policy)
            bucket['policy_collection_status'] = 'success'
        except ClientError as error:
            if error.response.get('Error', {}).get('Code') == 'NoSuchBucketPolicy':
                bucket['policy_collection_status'] = 'absent'
            else:
                self._record_context_issue('BucketPolicy')
                report_failure('Unable to verify S3 bucket policy')
        except Exception:
            self._record_context_issue('BucketPolicy')
            report_failure('Malformed or unavailable S3 bucket policy')

    @staticmethod
    def _policy_enforces_secure_transport(bucket):
        """Prove an unconditional deny of HTTP for bucket AND object requests."""
        policy = bucket.get('policy')
        if not isinstance(policy, dict):
            return False
        statements = policy.get('Statement', [])
        if isinstance(statements, dict):
            statements = [statements]
        if not isinstance(statements, list):
            return False
        name = bucket.get('Name') or bucket.get('name')
        if not name:
            return False
        for statement in statements:
            if not isinstance(statement, dict) or statement.get('Effect') != 'Deny':
                continue
            principal = statement.get('Principal')
            if principal not in ('*', {'AWS': '*'}):
                continue
            actions = statement.get('Action', [])
            if isinstance(actions, str):
                actions = [actions]
            if not isinstance(actions, list) or not any(
                action in ('*', 's3:*') for action in actions
            ):
                continue
            resources = statement.get('Resource', [])
            if isinstance(resources, str):
                resources = [resources]
            if not isinstance(resources, list):
                continue
            has_bucket = any(
                value == '*' or value.endswith(':s3:::' + name)
                for value in resources if isinstance(value, str)
            )
            has_objects = any(
                value == '*' or value.endswith(':s3:::' + name + '/*')
                for value in resources if isinstance(value, str)
            )
            if not has_bucket or not has_objects:
                continue
            conditions = statement.get('Condition', {})
            if not isinstance(conditions, dict) or set(conditions) != {'Bool'}:
                continue
            bools = conditions.get('Bool')
            if not isinstance(bools, dict):
                continue
            normalized = {k.lower(): v for k, v in bools.items()
                          if isinstance(k, str)}
            if set(normalized) - {'aws:securetransport', 'aws:principalisawsservice'}:
                continue
            secure = normalized.get('aws:securetransport')
            if str(secure).lower() != 'false':
                continue
            if ('aws:principalisawsservice' in normalized and
                    str(normalized['aws:principalisawsservice']).lower() != 'false'):
                continue
            return True
        return False

    def _set_s3_bucket_secure_transport(self, bucket: {}):
        state = bucket.get('policy_collection_status')
        if state == 'absent':
            bucket['secure_transport_enabled'] = False
        elif state == 'success':
            bucket['secure_transport_enabled'] = self._policy_enforces_secure_transport(
                bucket
            )
        else:
            bucket['secure_transport_enabled'] = None
            self._record_context_issue('SecureTransportEvidence')
