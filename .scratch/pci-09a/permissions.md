# Azure permissions, endpoints and SDK strategy

**This is the plan.** What the collectors really need is in the generated [matrix](../../docs/azure/PERMISSIONS.md) and
[custom role](../../docs/azure/piarun-azure-reader-role.json). `tools/azure_permissions.py` writes them, and a test compares them with the collectors.

[Spec](spec.md) · [Programme charter](../pci-programme/spec.md)

## Credentials and cloud profiles

| Selection | Independent adapter proposal | Compatibility and acceptance |
| --- | --- | --- |
| `--cli` | Explicit opt-in to Azure CLI for the configured tenant/cloud. Validate subscription and tenant before collection. | Preserve flag. Mock invocation and errors. Test no opportunistic CLI fallback and no CLI use in offline tests. |
| `--user-account-browser` | Preserve explicitly selected device-code behavior initially. Review an interactive browser credential with a registered application and MFA-capable tenant policy as a separate option. | Verify delegated Graph permissions and tenant restrictions. Owner approves any application-registration or default flow change. |
| `--service-principal`, `--file-auth` | Use explicit tenant and client ID, and access the explicitly supplied secret source only during authentication. Validate types and source. Existing file route may be retained after review. | Legacy flags and programmatic interfaces remain available. No discovery, report persistence or terminal echo. Test with in-memory synthetic inputs. |
| `--msi` | Explicit managed identity, system- or selected user-assigned identity. Confirm named deployment and expected tenant/cloud. | No metadata probing in offline environments. Mock credential implementation and all token audiences; refuse unsupported cloud/mode combinations. |
| `--user-account` | Password credential remains in the compatibility route during transition. Independent route recommends a supported interactive or workload flow. | Microsoft deprecates this credential because it cannot do MFA. Owner approves changed behavior; never silently reinterpret the flag. [Microsoft credential reference](https://learn.microsoft.com/en-us/python/api/azure-identity/azure.identity.usernamepasswordcredential?view=azure-python) |
| Certificate and workload federation | Evaluate explicit credential options after minimal Azure Public capability. If approved, use explicitly named tenant/client and caller-supplied certificate or federated token source. | No default credential chain. No secret file inspection in planning or ambient authentication during tests. Document app registration and trust requirements. |

Azure Public uses the tenant at `login.microsoftonline.com`, the ARM host `management.azure.com` and Graph `graph.microsoft.com`.
Configure authority, management endpoint, management token audience, Graph endpoint and Graph token audience as one reviewed cloud
profile. The ARM OAuth audience is set from the selected SDK cloud/operation contract, independently of the Graph `.default` scope.
Reject mixed profiles, caller-supplied arbitrary hosts and cross-tenant redirects/continuations. US Government (including DoD Graph)
and China have distinct Graph hosts, and some APIs differ or are unavailable. Record per-operation and per-auth-mode support and tenant
endpoint fixtures before advertising any sovereign cloud. This plan treats those profiles as unverified. [Graph national clouds](https://learn.microsoft.com/en-us/graph/deployments)

Explicit subscription IDs take precedence over discovery; reject incompatible selectors. Verify each selected subscription via ARM.
The all-subscriptions selector walks visible subscriptions within the selected tenant and records that visibility boundary. Management
groups and inherited assignments require explicitly named scopes, separate reads and evidence of observed ancestors; avoid root
traversal or grants by default. If selected visibility is partial, preserve requested IDs, record which scope could not be read, and
never infer access or ownership. Tenant-only Graph scope, subscription account scope and resource group scope stay distinct.
[Management groups](https://learn.microsoft.com/en-us/azure/governance/management-groups/overview)

## Read-only permission matrix

Operation families below are planning candidates. Collector tickets pin exact REST paths, request verbs, stable API versions, read
actions, field lists, and permissions per credential and cloud. Synthetic transport tests reject requests outside that manifest. ARM
Reader is a documented simple compatibility option at the least named scope; the recommended operational deliverable is a narrower
custom read role generated from verified operations. Reader grants control-plane reads and no data-plane rights. Graph permissions
require separate consent and may also require a delegated user role. Scope or feature absence is visible. [Azure Reader](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/general#reader)

| Surface | Intended operations and permissions | Boundaries |
| --- | --- | --- |
| ARM scope | Read subscriptions and resource groups; read named management groups and membership for optional ancestor context. Candidate namespaces `Microsoft.Resources/subscriptions[/resourceGroups]/read`, `Microsoft.Management/managementGroups/read` and operation-specific descendant reads. | No registration, access elevation, policy simulation or discovery outside selected tenant. Optional Resource Graph requires scoped read visibility and its documented query operation. Use read-only KQL and bounded paging if approved, and reconcile with ARM for security-critical evidence. |
| Entra basic | Graph v1.0 list users (`User.Read.All` for application), groups and members (test `GroupMember.Read.All` and limited member properties), applications and service principals (`Application.Read.All`). | Select minimum fields. Guest and membership are contextual; unresolved/hidden membership is unknown. No `Directory.Read.All` default or writes. Document delegated permissions separately. [Users](https://learn.microsoft.com/en-us/graph/api/user-list) · [Groups](https://learn.microsoft.com/en-us/graph/api/group-list) · [Applications](https://learn.microsoft.com/en-us/graph/api/application-list) · [Service principals](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list) |
| Entra policy and privileged roles | Authorization policy and Conditional Access policy readers (start with documented `Policy.Read.All` for app-only), directory role assignments (`RoleManagement.Read.Directory`); check targeted PIM read permission and licensing before inclusion. | Independent opt-in grants and denied behavior. Do not fetch authentication methods, sign-in records or secret material. Do not treat policy configuration as MFA enforcement for every sign-in. [Authorization policy](https://learn.microsoft.com/en-us/graph/api/authorizationpolicy-get) · [Conditional Access](https://learn.microsoft.com/en-us/graph/api/conditionalaccessroot-list-policies) · [Role assignments](https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roleassignments) |
| Azure RBAC | `Microsoft.Authorization/roleAssignments/read`, `roleDefinitions/read`, optional `denyAssignments/read` at selected scopes. Verify distinct scheduled eligibility, policy and exemption read actions before opt-in. | No role writes. Keep assignment scope, role ID, principal ID, condition and source of inheritance. Inaccessible ancestors or unresolved identities are explicit. [Azure permissions reference](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/management-and-governance) |
| Networking and compute | Specific `Microsoft.Network` reads for VNets/subnets, NSGs/rules, NICs, public IPs, private endpoint metadata, routes, watchers and flow logs. Specific `Microsoft.Compute` reads for VMs, disks, snapshots, images and VM extension identity; evaluate scale sets separately. | No Network Watcher diagnostic actions, traffic probes, VM Run Command, extension protected settings or custom data. Document unsupported joins and evidence of public exposure without asserting reachability. |
| Storage and Key Vault | `Microsoft.Storage/storageAccounts/read` and management-plane blob service/container metadata reads. `Microsoft.KeyVault/vaults/read` and necessary network/diagnostic configuration reads. | No SAS generation, access key lists or values, blob contents, storage or vault data-plane roles. Key age only from reviewed safe metadata. [ARM Blob Containers List](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-containers/list) |
| SQL and Flexible Servers | Specific `Microsoft.Sql`, `Microsoft.DBforPostgreSQL` and `Microsoft.DBforMySQL` control-plane reads for server/database settings, firewall, audit, encryption, Defender configuration and documented safe parameter responses. | No database connection, login data, query/audit payloads, credential-bound storage settings or key material. Document unsupported legacy SKU/API. |
| Defender and Azure Monitor | `Microsoft.Security` reads for pricings, named settings and safe assessment status and contact metadata; `Microsoft.Insights` reads for diagnostic settings/categories, activity log alerts and data collection metadata. | A separate Security Reader bundle can be offered for verified scopes. No alert payload ingestion by default, raw logs, enable actions or remediation. [Defender permissions](https://learn.microsoft.com/en-us/azure/defender-for-cloud/permissions) · [Diagnostic settings](https://learn.microsoft.com/en-us/azure/azure-monitor/platform/diagnostic-settings) |
| App Service | `Microsoft.Web/sites/read` and narrowly verified configuration, slot and auth status operations with safe response contracts. | Some configuration/auth endpoints can carry connection information, secrets or SAS references. Leave the field unknown or use verified non-sensitive metadata if safe projection at the API boundary is unavailable. No app-setting, connection-string, publishing credential or function-key lists. [Configuration API](https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/get-configuration) · [Auth Settings V2 API](https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/get-auth-settings-v-2) |

## SDK and API version policy

- Start with the pins in [requirements.txt](../../requirements.txt), including `azure-identity==1.27.1`, `msgraph-core==0.2.2`, the
  older shared RDBMS management package and the M11 SQL SDK. Keep the existing Identity security fix. CVE-2024-35255 was a local
  sign-in data disclosure risk from a race, remediated by the maintained Identity upgrade in ticket 62. Verify all resolved direct
  and transitive dependencies against publisher advisories and licence notices before each admission. [Microsoft advisory](https://github.com/advisories/GHSA-m5vv-6r4h-3vj9)
- Default to a small typed Graph v1.0 transport using maintained Azure Identity and existing HTTP plumbing when it covers the selected
  endpoints. Compare the supported Microsoft Graph SDK if needed and document footprint, licensing and offline mocking before adding
  it. Retire the older Graph dependency only where the compatibility route permits. Graph `beta` is excluded from accepted evidence.
- Use maintained service-specific ARM SDKs where they expose suitable stable operations and a clean, testable lifecycle. Prefer
  explicit stable REST for unsupported SDK operations, with verified model and permissions. Record endpoint, selected stable API version,
  explicit fields, SDK package/version, support region/cloud, deprecation, licence, changelog and wheel evidence in one manifest per
  slice. Candidate SDK releases are verified as part of ticket 04 and per collector, since a published version alone does not establish
  this repository's compatibility. Resolve and lock/test Azure-specific constraints separately on Python 3.14.
  [Azure SDK release index](https://azure.github.io/azure-sdk/releases/latest/all/python.html)
- Documented starting REST candidates include subscriptions `2022-12-01`, ARM role assignment listing `2022-04-01` and Defender
  plans `2024-01-01`. These are version anchors for the offline compatibility proofs. The documented modern diagnostic-settings List
  example uses `2021-05-01-preview`. Ticket 18 must verify a supported stable equivalent or surface the coverage limit and request a
  narrow owner-approved exception before enabling any preview API. No silent preview fallback or blanket waiver.
  [Subscriptions](https://learn.microsoft.com/en-us/rest/api/resources/subscriptions/get?view=rest-resources-2022-12-01) ·
  [Role assignments](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-scope?view=rest-authorization-2022-04-01) ·
  [Defender plans](https://learn.microsoft.com/en-us/rest/api/defenderforcloud/pricings/list?view=rest-defenderforcloud-2024-01-01) ·
  [Diagnostic settings List](https://learn.microsoft.com/en-us/rest/api/monitor/diagnostic-settings/list?view=rest-monitor-2021-05-01-preview)
- Follow approved Graph `@odata.nextLink` and ARM `nextLink` as opaque continuations after scheme/authority/path validation. Apply
  documented Graph headers on later requests. Deny malformed or cross-origin links before attaching a token. Respect `Retry-After`,
  cap retries and preserve partial pages; detect cursor loops. Use operation-specific 404 interpretation and API-specific stop
  conditions. Resource Graph, if approved, uses its documented pagination and consistency caveats, never a silently clipped inventory.
  [Graph paging](https://learn.microsoft.com/en-us/graph/paging) · [ARM limits](https://learn.microsoft.com/en-us/azure/azure-resource-manager/resource-manager-request-limits) · [Resource Graph pagination](https://learn.microsoft.com/en-us/azure/governance/resource-graph/concepts/paging-results)
