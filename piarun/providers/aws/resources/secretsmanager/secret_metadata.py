"""The secrets of a Region without their values."""
from datetime import datetime, timezone

from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked
from piarun.providers.aws.resources.secretsmanager.secret_status import add_statuses

FIELDS = {
    'arn': 'ARN', 'name': 'Name', 'description': 'Description', 'kms': 'KmsKeyId', 'created_date': 'CreatedDate',
    'last_changed_date': 'LastChangedDate', 'last_accessed_date': 'LastAccessedDate', 'last_rotated_date': 'LastRotatedDate',
    'next_rotation_date': 'NextRotationDate', 'deleted_date': 'DeletedDate', 'owning_service': 'OwningService',
    'primary_region': 'PrimaryRegion', 'replication_status': 'ReplicationStatus', 'tags': 'Tags',
    'rotation_enabled': 'RotationEnabled', 'rotation_lambda_arn': 'RotationLambdaARN'}


class Secrets(ListedInRegion):
    async def fetch_all(self):
        raw_secrets = await self.facade.secretsmanager.get_secrets(self.region)
        as_of = datetime.now(timezone.utc)  # One moment for all, so that equal dates get equal verdicts.
        await self._add_entries(raw_secrets, lambda raw_secret: self._parse_secret(raw_secret, as_of))

    def _parse_secret(self, raw_secret, as_of=None):
        """as_of: the moment that dates are compared with. Now, if it is missing."""
        secret = picked(raw_secret, **FIELDS)
        secret['id'] = get_non_provider_id(secret['arn'])
        add_statuses(secret, raw_secret, as_of or datetime.now(timezone.utc))
        return secret['id'], secret
