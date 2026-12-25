from ScoutSuite.providers.aws.resources.base import AWSResources

# Thresholds of the AWS Foundational Security Best Practices control Cognito.3.
MINIMUM_LENGTH = 8
TEMPORARY_PASSWORD_DAYS = 7
CHARACTER_KINDS = {'RequireLowercase': 'lowercase letters', 'RequireUppercase': 'uppercase letters',
                   'RequireNumbers': 'numbers', 'RequireSymbols': 'symbols'}


def password_weaknesses(policy):
    """Differences from the AWS baseline, in words."""
    found = []
    if policy['MinimumLength'] < MINIMUM_LENGTH:
        found.append(f'fewer than {MINIMUM_LENGTH} characters allowed')
    found += [f'{kind} not required' for key, kind in CHARACTER_KINDS.items() if policy.get(key) is not True]
    if (policy.get('TemporaryPasswordValidityDays') or 0) > TEMPORARY_PASSWORD_DAYS:
        found.append(f'temporary passwords valid for more than {TEMPORARY_PASSWORD_DAYS} days')
    return found


def mfa_status(details, factors):
    """off only where a password alone is enough to sign in."""
    status = {'OFF': 'off', 'OPTIONAL': 'optional', 'ON': 'required'}.get(details.get('MfaConfiguration'), 'unknown')
    return 'passwordless_sign_in' if status == 'off' and set(factors) - {'PASSWORD'} else status


class UserPools(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.cognito.get_user_pools(self.region):
            self[raw['Id']] = self._parse_user_pool(raw)

    def _parse_user_pool(self, raw):
        failed, details = raw['_details'] is None, raw['_details'] or {}
        policies = details.get('Policies') or {}
        password = policies.get('PasswordPolicy') or {}
        readable = 'MinimumLength' in password
        weaknesses = password_weaknesses(password) if readable else []
        factors = (policies.get('SignInPolicy') or {}).get('AllowedFirstAuthFactors') or []
        threat_protection = (details.get('UserPoolAddOns') or {}).get('AdvancedSecurityMode') or 'OFF'
        admin_only = (details.get('AdminCreateUserConfig') or {}).get('AllowAdminCreateUserOnly')
        recovery = (details.get('AccountRecoverySetting') or {}).get('RecoveryMechanisms') or []
        email, key = details.get('EmailConfiguration') or {}, details.get('KeyConfiguration') or {}
        return {
            'id': raw['Id'], 'name': raw.get('Name') or raw['Id'], 'region': self.region,
            'arn': details.get('Arn') or
            f"arn:{self.facade.partition}:cognito-idp:{self.region}:{self.facade.owner_id}:userpool/{raw['Id']}",
            'configuration_status': 'failed' if failed else 'complete',
            'created': str(raw.get('CreationDate') or ''), 'modified': str(raw.get('LastModifiedDate') or ''),
            'tier': details.get('UserPoolTier'), 'estimated_users': details.get('EstimatedNumberOfUsers'),
            'domain': details.get('Domain'), 'custom_domain': details.get('CustomDomain'),
            'mfa_status': mfa_status(details, factors), 'first_factors': factors,
            'password_policy': password, 'password_weaknesses': weaknesses,
            'password_policy_status': 'unknown' if not readable else 'weak' if weaknesses else 'strong',
            'threat_protection': 'unknown' if failed else
            {'OFF': 'off', 'AUDIT': 'audit_only', 'ENFORCED': 'enforced'}.get(threat_protection, 'unknown'),
            'self_registration': {True: 'closed', False: 'open'}.get(admin_only, 'unknown'),
            'deletion_protection': {'ACTIVE': 'enabled', 'INACTIVE': 'disabled'}.get(
                details.get('DeletionProtection'), 'unknown'),
            'sign_in_attributes': (details.get('UsernameAttributes') or []) + (details.get('AliasAttributes') or []),
            'verified_attributes': details.get('AutoVerifiedAttributes') or [],
            'verified_before_update': (details.get('UserAttributeUpdateSettings') or {}).get(
                'AttributesRequireVerificationBeforeUpdate') or [],
            'recovery_mechanisms': [row.get('Name') for row in sorted(recovery, key=lambda row: row.get('Priority') or 0)],
            # A trigger is an ARN, or a structure that holds one.
            'lambda_triggers': {name: value.get('LambdaArn') if isinstance(value, dict) else value
                                for name, value in (details.get('LambdaConfig') or {}).items() if name != 'KMSKeyID'},
            'kms_key_id': key.get('KmsKeyArn') or (details.get('LambdaConfig') or {}).get('KMSKeyID'),
            'email_sender': email.get('EmailSendingAccount'), 'email_source_arn': email.get('SourceArn'),
            # The external ID next to this role is left out: it protects the role against use by others.
            'sms_role_arn': (details.get('SmsConfiguration') or {}).get('SnsCallerArn'),
            'clients': [{'id': row['ClientId'], 'name': row.get('ClientName')} for row in raw['_clients']],
            'clients_status': raw['_clients_status'], 'tags': details.get('UserPoolTags') or {},
        }
