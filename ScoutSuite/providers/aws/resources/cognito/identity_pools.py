from ScoutSuite.providers.aws.resources.base import AWSResources


class IdentityPools(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.cognito.get_identity_pools(self.region):
            self[raw['IdentityPoolId']] = self._parse_identity_pool(raw)

    def _parse_identity_pool(self, raw):
        failed, details, roles = raw['_details'] is None, raw['_details'] or {}, raw['_roles'] or {}
        return {
            'id': raw['IdentityPoolId'], 'name': raw.get('IdentityPoolName') or raw['IdentityPoolId'], 'region': self.region,
            'arn': f"arn:{self.facade.partition}:cognito-identity:{self.region}:{self.facade.owner_id}:"
                   f"identitypool/{raw['IdentityPoolId']}",
            'configuration_status': 'failed' if failed else 'complete',
            'guest_access': {True: 'enabled', False: 'disabled'}.get(details.get('AllowUnauthenticatedIdentities'), 'unknown'),
            # AWS leaves the setting out while it is off.
            'classic_flow': 'unknown' if failed else 'allowed' if details.get('AllowClassicFlow') is True else 'denied',
            'roles_status': 'failed' if raw['_roles'] is None else 'complete',
            'guest_role_arn': (roles.get('Roles') or {}).get('unauthenticated'),
            'authenticated_role_arn': (roles.get('Roles') or {}).get('authenticated'),
            'role_mappings': roles.get('RoleMappings') or {},
            'user_pool_providers': [{
                'name': row.get('ProviderName'), 'client_id': row.get('ClientId'),
                'server_side_token_check': row.get('ServerSideTokenCheck') is True,
            } for row in details.get('CognitoIdentityProviders') or []],
            'login_providers': details.get('SupportedLoginProviders') or {},
            'openid_provider_arns': details.get('OpenIdConnectProviderARNs') or [],
            'saml_provider_arns': details.get('SamlProviderARNs') or [],
            'developer_provider': details.get('DeveloperProviderName'), 'tags': details.get('IdentityPoolTags') or {},
        }
