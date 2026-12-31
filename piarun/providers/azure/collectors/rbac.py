"""PCI-09A.09 scoped Azure Resource Manager authorization metadata."""

from piarun.providers.azure.collectors.api import CollectionOperation


_ROOT = '/subscriptions/{subscription}/providers/Microsoft.Authorization/'
_COMMON = ('id', 'name', 'type')
_AUDIT = ('properties.createdOn', 'properties.createdBy', 'properties.updatedOn', 'properties.updatedBy')
_PERMISSIONS = ('properties.permissions.actions', 'properties.permissions.notActions',
                'properties.permissions.dataActions', 'properties.permissions.notDataActions')
_ASSIGNMENT = ('properties.principalId', 'properties.principalType', 'properties.roleDefinitionId',
               'properties.scope', 'properties.condition', 'properties.conditionVersion')
_SYSTEM = ('systemData.createdAt', 'systemData.createdBy', 'systemData.createdByType',
           'systemData.lastModifiedAt', 'systemData.lastModifiedBy', 'systemData.lastModifiedByType')
_DENY = ('properties.denyAssignmentName', 'properties.description', 'properties.scope',
         'properties.doNotApplyToChildScopes', 'properties.isSystemProtected', 'properties.principals.id',
         'properties.principals.type', 'properties.excludePrincipals.id', 'properties.excludePrincipals.type')
_ELIGIBLE = ('properties.memberType', 'properties.status', 'properties.createdOn',
             'properties.startDateTime', 'properties.endDateTime', 'properties.roleEligibilityScheduleId',
             'properties.expandedProperties.scope.id', 'properties.expandedProperties.scope.displayName',
             'properties.expandedProperties.scope.type', 'properties.expandedProperties.roleDefinition.id',
             'properties.expandedProperties.roleDefinition.displayName',
             'properties.expandedProperties.roleDefinition.type',
             'properties.expandedProperties.principal.id', 'properties.expandedProperties.principal.displayName',
             'properties.expandedProperties.principal.email', 'properties.expandedProperties.principal.type')
_AUTH_VERSION = '2022-04-01'

RBAC_OPERATIONS = (
    CollectionOperation('rbac.assignments', _ROOT + 'roleAssignments', _AUTH_VERSION, 'role_assignment',
                        'Microsoft.Authorization/roleAssignments/read',
                        (*_COMMON, *_AUDIT, *_SYSTEM, *_ASSIGNMENT, 'properties.description',
                         'properties.delegatedManagedIdentityResourceId')),
    CollectionOperation('rbac.definitions', _ROOT + 'roleDefinitions', _AUTH_VERSION, 'role_definition',
                        'Microsoft.Authorization/roleDefinitions/read',
                        (*_COMMON, *_PERMISSIONS, *_AUDIT, 'properties.roleName', 'properties.type',
                         'properties.assignableScopes', 'properties.description')),
    CollectionOperation('rbac.deny_assignments', _ROOT + 'denyAssignments', _AUTH_VERSION, 'deny_assignment',
                        'Microsoft.Authorization/denyAssignments/read', (*_COMMON, *_DENY, *_PERMISSIONS)),
    CollectionOperation('rbac.eligible_assignments', _ROOT + 'roleEligibilityScheduleInstances', '2020-10-01',
                        'role_eligibility_schedule_instance', 'Microsoft.Authorization/roleEligibilityScheduleInstances/read',
                        (*_COMMON, *_ASSIGNMENT, *_ELIGIBLE), query=(('$filter', 'atScope()'),)),
)

MG_MEMBERSHIP = CollectionOperation(
    'rbac.management_group_membership', '/subscriptions/{subscription}', '2020-05-01', 'management_group_membership',
    'Microsoft.Management/managementGroups/subscriptions/read',
    (*_COMMON, 'properties.tenant', 'properties.displayName', 'properties.state', 'properties.parent.id'),
    paginated=False,
)
RBAC_OPTIONAL = frozenset({'rbac.deny_assignments', 'rbac.eligible_assignments'})
