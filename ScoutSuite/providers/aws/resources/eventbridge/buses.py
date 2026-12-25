from ScoutSuite.providers.aws.facade.listing import status_of
from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.aws.resources.public_policy import load_policy
from ScoutSuite.providers.aws.resources.secretsmanager.secrets import analyze_policy
from ScoutSuite.providers.utils import get_non_provider_id


def account_of(arn):
    """The account ID in an ARN, or None if it has none."""
    parts = str(arn).split(':')
    return parts[4] if len(parts) > 5 and parts[4].isdigit() else None


class Buses(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.eventbridge.get_event_buses(self.region):
            key, bus = self._parse_bus(raw)
            self[key] = bus

    def _parse_bus(self, raw):
        # Names of partner event buses contain dots and slashes.
        key = get_non_provider_id(raw['Arn'])
        policy, policy_status = load_policy(raw.get('Policy'))
        exposure, principals = analyze_policy(policy, policy_status, self.facade.owner_id)
        return key, {
            'id': key, 'name': raw['Name'], 'arn': raw['Arn'], 'region': self.region, 'description': raw.get('Description'),
            'created': str(raw.get('CreationTime') or ''), 'managed_by': raw.get('ManagedBy'),
            'policy': policy, 'policy_status': policy_status, 'policy_exposure': exposure,
            'policy_external_principals': principals,
            'rules_status': status_of(raw['_rules']), 'rules_count': len(raw['_rules']),
            'rules': dict(self._parse_rule(rule) for rule in raw['_rules']),
        }

    def _parse_rule(self, raw):
        key = get_non_provider_id(raw['Arn'])
        targets = [{
            'id': target['Id'], 'arn': target['Arn'], 'role_arn': target.get('RoleArn'),
            'external_account': account_of(target['Arn']) not in (None, self.facade.owner_id),
            'dead_letter_queue_arn': (target.get('DeadLetterConfig') or {}).get('Arn'),
            'maximum_retry_attempts': (target.get('RetryPolicy') or {}).get('MaximumRetryAttempts'),
        } for target in raw['_targets']]
        external = [target['arn'] for target in targets if target['external_account']]
        status = status_of(raw['_targets'])
        return key, {
            'id': key, 'name': raw['Name'], 'arn': raw['Arn'], 'state': raw.get('State'), 'description': raw.get('Description'),
            'event_pattern': raw.get('EventPattern'), 'schedule': raw.get('ScheduleExpression'),
            'role_arn': raw.get('RoleArn'), 'managed_by': raw.get('ManagedBy'),
            'targets': targets, 'targets_status': status, 'external_targets': external,
            'external_target_status': 'disabled' if raw.get('State') == 'DISABLED' else 'external' if external else
            'unknown' if status == 'failed' or not raw.get('State') else 'none',
        }
