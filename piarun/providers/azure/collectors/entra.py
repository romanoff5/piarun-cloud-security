"""PCI-09A.08 Microsoft Entra inventory over stable Microsoft Graph GET routes."""

from piarun.providers.azure.collectors.api import CollectionOperation


_USER = ('id', 'displayName', 'userPrincipalName', 'userType', 'mail', 'createdDateTime', 'externalUserState')
_GROUP = ('id', 'displayName', 'description', 'groupTypes', 'mail', 'mailEnabled',
          'securityEnabled', 'visibility', 'isAssignableToRole', 'createdDateTime')
_APP = ('id', 'appId', 'displayName', 'signInAudience', 'createdDateTime', 'publisherDomain')
_PRINCIPAL = ('id', 'appId', 'displayName', 'appOwnerOrganizationId', 'servicePrincipalType',
              'accountEnabled', 'appRoleAssignmentRequired', 'signInAudience')
_ROLE = ('id', 'principalId', 'roleDefinitionId', 'directoryScopeId', 'appScopeId')
_DEFINITION = ('id', 'displayName', 'description', 'isBuiltIn', 'isEnabled', 'templateId', 'version',
               'rolePermissions.allowedResourceActions', 'rolePermissions.excludedResourceActions',
               'rolePermissions.condition')
_AUTHORIZATION = (
    'id', 'displayName', 'description', 'allowInvitesFrom', 'allowedToSignUpEmailBasedSubscriptions',
    'allowedToUseSSPR', 'blockMsolPowerShell', 'guestUserRoleId',
    'defaultUserRolePermissions.allowedToCreateApps', 'defaultUserRolePermissions.allowedToCreateSecurityGroups',
    'defaultUserRolePermissions.allowedToCreateTenants', 'defaultUserRolePermissions.allowedToReadOtherUsers',
    'defaultUserRolePermissions.permissionGrantPoliciesAssigned',
)
_CONDITIONS = (
    'applications.includeApplications', 'applications.excludeApplications',
    'applications.includeUserActions', 'applications.includeAuthenticationContextClassReferences',
    'applications.applicationFilter.mode', 'applications.applicationFilter.rule',
    'clientApplications.includeServicePrincipals', 'clientApplications.excludeServicePrincipals',
    'clientApplications.servicePrincipalFilter.mode', 'clientApplications.servicePrincipalFilter.rule',
    'clientAppTypes', 'devices.deviceFilter.mode', 'devices.deviceFilter.rule',
    'locations.includeLocations', 'locations.excludeLocations',
    'platforms.includePlatforms', 'platforms.excludePlatforms',
    'signInRiskLevels', 'userRiskLevels', 'servicePrincipalRiskLevels',
    'users.includeUsers', 'users.excludeUsers', 'users.includeGroups', 'users.excludeGroups',
    'users.includeRoles', 'users.excludeRoles',
    'users.includeGuestsOrExternalUsers.guestOrExternalUserTypes',
    'users.includeGuestsOrExternalUsers.externalTenants.membershipKind',
    'users.includeGuestsOrExternalUsers.externalTenants.members',
    'users.excludeGuestsOrExternalUsers.guestOrExternalUserTypes',
    'users.excludeGuestsOrExternalUsers.externalTenants.membershipKind',
    'users.excludeGuestsOrExternalUsers.externalTenants.members',
)
_CA = ('id', 'displayName', 'state', 'createdDateTime', 'modifiedDateTime', 'templateId',
       *(f'conditions.{field}' for field in _CONDITIONS),
       'grantControls.operator', 'grantControls.builtInControls', 'grantControls.customAuthenticationFactors',
       'grantControls.termsOfUse', 'grantControls.authenticationStrength.id',
       'grantControls.authenticationStrength.displayName', 'grantControls.authenticationStrength.policyType',
       'grantControls.authenticationStrength.requirementsSatisfied')
_CA_SELECT = ('id', 'displayName', 'state', 'createdDateTime', 'modifiedDateTime', 'templateId',
              'conditions', 'grantControls')


def _select(fields: tuple[str, ...]) -> tuple[tuple[str, str], ...]:
    roots = dict.fromkeys(field.split('.')[0] for field in fields if not field.startswith('@'))
    return (('$select', ','.join(roots)),)


ENTRA_OPERATIONS = (
    CollectionOperation('aad.users', '/users', 'v1.0', 'user', 'User.Read.All',
                        _USER, graph=True, query=_select(_USER)),
    CollectionOperation('aad.groups', '/groups', 'v1.0', 'group', 'GroupMember.Read.All',
                        _GROUP, graph=True, query=_select(_GROUP)),
    CollectionOperation('aad.group_members', '/groups/{parent_id}/members', 'v1.0', 'group_member',
                        'GroupMember.Read.All', ('id', '@odata.type'), graph=True, parent='aad.groups',
                        query=_select(('id',))),
    CollectionOperation('aad.applications', '/applications', 'v1.0', 'application',
                        'Application.Read.All', (*_APP, '@odata.type'), graph=True, query=_select(_APP)),
    CollectionOperation('aad.service_principals', '/servicePrincipals', 'v1.0', 'service_principal',
                        'Application.Read.All', (*_PRINCIPAL, '@odata.type'), graph=True, query=_select(_PRINCIPAL)),
    CollectionOperation('aad.authorization_policy', '/policies/authorizationPolicy', 'v1.0',
                        'authorization_policy', 'Policy.Read.All', _AUTHORIZATION, graph=True, paginated=False,
                        singleton_key='authorizationPolicy'),
    CollectionOperation('aad.conditional_access', '/identity/conditionalAccess/policies', 'v1.0',
                        'conditional_access_policy', 'Policy.Read.All', _CA, graph=True, query=_select(_CA_SELECT)),
    CollectionOperation('aad.role_assignments', '/roleManagement/directory/roleAssignments', 'v1.0',
                        'directory_role_assignment', 'RoleManagement.Read.Directory', _ROLE, graph=True,
                        query=_select(_ROLE)),
    CollectionOperation('aad.role_definitions', '/roleManagement/directory/roleDefinitions', 'v1.0',
                        'directory_role_definition', 'RoleManagement.Read.Directory', _DEFINITION, graph=True,
                        query=_select(_DEFINITION)),
)

ENTRA_OPTIONAL = frozenset({
    'aad.authorization_policy', 'aad.conditional_access', 'aad.role_assignments', 'aad.role_definitions',
})
