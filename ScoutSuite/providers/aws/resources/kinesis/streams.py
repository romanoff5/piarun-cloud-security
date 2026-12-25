from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.aws.resources.public_policy import load_policy
from ScoutSuite.providers.aws.resources.secretsmanager.secrets import analyze_policy
from ScoutSuite.providers.utils import get_non_provider_id


class Streams(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.kinesis.get_streams(self.region):
            key, stream = self._parse_stream(raw)
            self[key] = stream

    def _parse_stream(self, raw):
        # Stream names can contain dots.
        key, details = get_non_provider_id(raw['name']), raw['details'] or {}
        policy, policy_status = ({}, 'unknown') if raw['policy'] is None else load_policy(raw['policy'].get('Policy'))
        exposure, principals = analyze_policy(policy, policy_status, self.facade.owner_id)
        return key, {
            'id': key, 'name': raw['name'], 'region': self.region,
            'arn': details.get('StreamARN') or
            f"arn:{self.facade.partition}:kinesis:{self.region}:{self.facade.owner_id}:stream/{raw['name']}",
            'configuration_status': 'complete' if raw['details'] else 'failed',
            'status': details.get('StreamStatus'), 'created': str(details.get('StreamCreationTimestamp') or ''),
            'capacity_mode': (details.get('StreamModeDetails') or {}).get('StreamMode'),
            'retention_hours': details.get('RetentionPeriodHours'), 'open_shards': details.get('OpenShardCount'),
            'consumers': details.get('ConsumerCount'),
            'encryption_status': {'KMS': 'enabled', 'NONE': 'disabled'}.get(details.get('EncryptionType'), 'unknown'),
            'kms_key_id': details.get('KeyId'),
            'policy': policy, 'policy_status': policy_status, 'policy_exposure': exposure,
            'policy_external_principals': principals,
        }
