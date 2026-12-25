from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.utils import get_non_provider_id


class StateMachines(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.stepfunctions.get_state_machines(self.region):
            key, machine = self._parse_state_machine(raw)
            self[key] = machine

    def _parse_state_machine(self, raw):
        key = get_non_provider_id(raw['stateMachineArn'])
        details = raw['_details'] or {}
        logging, encryption = details.get('loggingConfiguration') or {}, details.get('encryptionConfiguration') or {}
        level = logging.get('level')
        return key, {
            'id': key, 'name': raw['name'], 'arn': raw['stateMachineArn'], 'region': self.region, 'type': raw['type'],
            'created': str(raw.get('creationDate') or ''),
            # A state machine that was listed but not described is unknown, not secure.
            'configuration_status': 'failed' if raw['_details'] is None else 'complete',
            'status': details.get('status'), 'description': details.get('description'), 'role_arn': details.get('roleArn'),
            'log_level': level,
            'logging_status': 'unknown' if not level else 'disabled' if level == 'OFF' else 'enabled',
            'log_destinations': [group['logGroupArn'] for group in (
                row.get('cloudWatchLogsLogGroup') or {} for row in logging.get('destinations') or [])
                if group.get('logGroupArn')],
            'execution_data_logging': 'unknown' if not level else
            'enabled' if level != 'OFF' and logging.get('includeExecutionData') is True else 'disabled',
            'xray_tracing': (details.get('tracingConfiguration') or {}).get('enabled') is True,
            'encryption_type': encryption.get('type'), 'kms_key_id': encryption.get('kmsKeyId'),
        }
