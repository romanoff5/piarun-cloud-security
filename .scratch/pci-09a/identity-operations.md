# Azure identity collector receipt

[Programme charter](../pci-programme/spec.md) · [Collector assignment](authorization.md#collector-assignment-2026-12-31) ·
[Permissions requirements](permissions.md)

The read declarations specify the exact response paths. All requests use Azure Public and are scoped by the explicit
credential and verified tenant or subscription. Optional reads require an explicit operation key. Permissions below are
the configured read capabilities, with no automatic grants. App-only and delegated execution still depend on consent and
any required tenant role. No finding implies effective privileges, MFA enforcement or tenant-wide entitlement completeness.

| Enabled operation | API and read permission | Retained evidence |
| --- | --- | --- |
| Entra users | Graph v1.0, `User.Read.All` | Object ID, type, enabled state, creation, principal name and approved directory metadata. [Users](https://learn.microsoft.com/en-us/graph/api/user-list) |
| Groups and direct membership | Graph v1.0, `GroupMember.Read.All` | Group identity, type and visibility, with member ID/type and permitted metadata. A missing member or hidden membership is incomplete. [Groups](https://learn.microsoft.com/en-us/graph/api/group-list) · [Members](https://learn.microsoft.com/en-us/graph/api/group-list-members) |
| Applications and service principals | Graph v1.0, `Application.Read.All` | Object and app IDs, tenant/publisher and application status metadata. No credential objects, hints, keys or secret values are requested. [Applications](https://learn.microsoft.com/en-us/graph/api/application-list) · [Principals](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list) |
| Authorization and Conditional Access policy | Graph v1.0, optional `Policy.Read.All` | Policy and target IDs, state, types, conditions, exclusions and allowed controls. [Authorization](https://learn.microsoft.com/en-us/graph/api/authorizationpolicy-get) · [Conditional Access](https://learn.microsoft.com/en-us/graph/api/conditionalaccessroot-list-policies) |
| Directory role assignments and definitions | Graph v1.0, optional `RoleManagement.Read.Directory` | Roles, permissions, principal IDs and directory/app scopes. [Role assignments](https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roleassignments) · [Role definitions](https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roledefinitions) |
| ARM RBAC assignments and definitions | ARM `2022-04-01`, `Microsoft.Authorization/roleAssignments/read` and `roleDefinitions/read` | Assignment and role IDs, principal, condition, data/management actions and exclusions with observed scope. [Assignments at scope](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-scope?view=rest-authorization-2022-04-01) |
| ARM deny and eligible assignments | ARM `2022-04-01` and `2020-10-01`, optional `denyAssignments/read` and `roleEligibilityScheduleInstances/read` | Declared exceptions, explicit scope, denied actions and time-bounded eligibility metadata. Active and eligible privilege remain distinct. [Authorization read permissions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/management-and-governance) |
| Named management group subscription membership | ARM `2020-05-01`, `Microsoft.Management/managementGroups/subscriptions/read` | Selected group and subscription relationship, only after returned tenant matches. No enumeration of unnamed ancestors or guesses about inherited roles. [Management-group hierarchy](https://learn.microsoft.com/en-us/azure/governance/management-groups/overview) |

Graph v1.0 group membership omits service principals in the documented direct-members API. It also has visibility limits
for hidden groups and records restricted directory objects. Application credential expiry is unavailable through the safe
projection. PIM, complete hidden membership, and unrequested management-group ancestry remain visible gaps. This route
is isolated and does not change legacy directory data or exceptions.
