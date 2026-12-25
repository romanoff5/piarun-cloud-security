import json

from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.aws.resources.public_policy import allows_everyone


def enabled_status(options, key='Enabled'):
    """enabled, disabled or unknown."""
    value = (options or {}).get(key)
    return {True: 'enabled', False: 'disabled'}.get(value, 'unknown')


def tls_status(policy):
    if policy == 'Policy-Min-TLS-1-0-2019-07':
        return 'weak'
    return 'strong' if str(policy).startswith('Policy-Min-TLS-1-2') else 'unknown'


def parse_policy(text):
    """(policy, status). A domain without a policy accepts no request that is not allowed by an IAM policy."""
    if not text:
        return {}, 'none'
    try:
        policy = json.loads(text)
    except (TypeError, ValueError):
        return {}, 'unknown'
    return (policy, 'present') if isinstance(policy, dict) else ({}, 'unknown')


def access_status(domain):
    """open, login_required, restricted, vpc or unknown."""
    if domain['configuration_status'] != 'complete':
        return 'unknown'
    if domain['vpc_id']:
        return 'vpc'
    if domain['policy_status'] == 'none':
        return 'restricted'
    everyone = allows_everyone(domain['policy'])
    if everyone is None:
        return 'unknown'
    if not everyone:
        return 'restricted'
    # Anonymous access is on while an existing domain moves to fine-grained access control.
    return 'login_required' if domain['fine_grained_access'] == 'enabled' and not domain['anonymous_access'] else 'open'


class Domains(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.opensearch.get_domains(self.region):
            self[raw['DomainName']] = self._parse_domain(raw)

    def _parse_domain(self, raw):
        name = raw['DomainName']
        vpc, endpoint = raw.get('VPCOptions') or {}, raw.get('DomainEndpointOptions') or {}
        security, encryption = raw.get('AdvancedSecurityOptions') or {}, raw.get('EncryptionAtRestOptions') or {}
        software = raw.get('ServiceSoftwareOptions') or {}
        policy, policy_status = parse_policy(raw.get('AccessPolicies'))
        logs = {kind: {'enabled': row.get('Enabled') is True, 'log_group_arn': row.get('CloudWatchLogsLogGroupArn')}
                for kind, row in (raw.get('LogPublishingOptions') or {}).items()}
        complete = 'ARN' in raw
        domain = {
            'id': name, 'name': name, 'region': self.region, 'domain_id': raw.get('DomainId'),
            'arn': raw.get('ARN') or f'arn:{self.facade.partition}:es:{self.region}:{self.facade.owner_id}:domain/{name}',
            # A domain that was listed but not described is unknown, not secure.
            'configuration_status': 'complete' if complete else 'failed',
            'engine_version': raw.get('EngineVersion'), 'state': raw.get('DomainProcessingStatus'),
            'being_deleted': raw.get('Deleted') is True,
            'endpoints': sorted({value for value in (
                raw.get('Endpoint'), raw.get('EndpointV2'), *(raw.get('Endpoints') or {}).values()) if value}),
            'custom_endpoint': endpoint.get('CustomEndpoint'),
            'custom_endpoint_certificate_arn': endpoint.get('CustomEndpointCertificateArn'),
            'vpc_id': vpc.get('VPCId'), 'subnet_ids': vpc.get('SubnetIds') or [],
            'security_group_ids': vpc.get('SecurityGroupIds') or [],
            'policy': policy, 'policy_status': policy_status,
            'fine_grained_access': enabled_status(security),
            'internal_user_database': security.get('InternalUserDatabaseEnabled') is True,
            'saml_enabled': (security.get('SAMLOptions') or {}).get('Enabled') is True,
            'anonymous_access': security.get('AnonymousAuthEnabled') is True,
            'dashboards_cognito_enabled': (raw.get('CognitoOptions') or {}).get('Enabled') is True,
            'encryption_at_rest': enabled_status(encryption), 'kms_key_id': encryption.get('KmsKeyId'),
            'node_to_node_encryption': enabled_status(raw.get('NodeToNodeEncryptionOptions')),
            'https_required': enabled_status(endpoint, 'EnforceHTTPS'),
            'tls_policy': endpoint.get('TLSSecurityPolicy'), 'tls_status': tls_status(endpoint.get('TLSSecurityPolicy')),
            'logs': logs,
            'audit_logs': 'unknown' if not complete else
            'enabled' if (logs.get('AUDIT_LOGS') or {}).get('enabled') else 'disabled',
            'software_version': software.get('CurrentVersion'), 'software_update_available': software.get('UpdateAvailable'),
            'software_update_version': software.get('NewVersion'),
        }
        domain['access_status'] = access_status(domain)
        return domain
