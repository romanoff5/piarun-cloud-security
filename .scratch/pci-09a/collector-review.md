# PCI-09A isolated collector review

[Programme charter](../pci-programme/spec.md) · [Collector assignment](authorization.md#collector-assignment-2026-12-31) ·
[Foundation review](foundation-review.md) · [Compatibility and provenance](collector-compatibility.md)

The Azure collector work is in the existing `../piarun-cloud-security-ticket-50` worktree. The accepted foundation is
`1761c37a`. Commit `b682fb73` records the assignment and compatibility boundary. Three independent authors produced
the initial collectors. The primary reviewer integrated their work, and one separately authorized clean-room writer
repaired the three consolidated findings. The implementation is committed as `2250caa9` (runtime and identity),
`331d03aa` (infrastructure) and `cbaa6f14` (platform). Each slice is local and reversible.

## Coverage and test status

The 70 distinct stable operation declarations include 9 Entra reads and 4 ARM role reads, with a separate, named
management-group membership check. Operation manifests and exact fields, versions, access and exclusions are described
in the [identity](identity-operations.md), [infrastructure](infrastructure-operations.md) and
[platform](platform-operations.md) receipts. Counts measure declared support and do not establish live service availability.

| Ticket | Implemented scope | Local result and limits |
| --- | --- | --- |
| 08 | Entra users, groups, members, apps and principals. Optional directory roles and policies. | Focused tests passed. Graph v1.0 service-principal group membership, hidden membership, credential expiry and PIM eligibility remain gaps. |
| 09 | Role assignments and definitions, optional deny and eligibility records, named management group proof. | Focused tests passed. Unnamed ancestor scopes, schedule reads and some effective privilege evidence remain gaps. |
| 10 | VNets, subnets, NSGs, rules, NICs, endpoints, routes and flow log configuration. | Focused tests passed. Configured paths give no reachability or log delivery proof. |
| 11 | VMs, disks, images, snapshots and extension identities. | Focused tests passed. Market/gallery and VM size eligibility are not derived. VHD URI is represented by presence only. |
| 12 | Storage accounts, Blob service and Blob container control-plane evidence. | Focused tests passed. Missing key age, unsupported account capabilities and unread child pages remain explicit. |
| 13 | Vault posture and private endpoint connections. | Focused tests passed. Diagnostic settings have no verified stable List API. |
| 14 | Azure SQL settings, firewall, TDE, safe audit, threat protection and express assessment metadata. | Focused tests passed. Classic VA and legacy alert-policy detail may carry sensitive values. |
| 15 | PostgreSQL Flexible Server posture, firewall and selected parameters. | Focused tests passed. PostgreSQL diagnostic settings need a stable API. |
| 16 | MySQL Flexible Server posture, firewall and selected parameters. | Focused tests passed. MySQL diagnostic settings need a stable API. |
| 17 | Defender plans and assessment state. | Focused tests passed. Contacts lack a stable API, and per-resource plan coverage is outside the collected scope. |
| 18 | Azure Monitor Activity Log alerts and legacy export configuration. | Focused tests passed. Stable diagnostic settings and categories were unverified. Action-group payloads can contain sensitive callback metadata. |
| 19 | App Service sites, slots, site private endpoints and publishing policies. | Focused tests passed. Site and slot configuration can carry secrets. Narrow permissions for auth settings and slot endpoint details remain unverified. |

| Verification | Result |
| --- | --- |
| Focused collector suite | 21 passed and 12 subtests passed. The six platform cases that failed before repair now pass. |
| Azure foundation, legacy compatibility and collectors under the default offline guard | 88 passed and 69 subtests passed. The existing `dateutil` deprecation warning remains. |
| Foundation and collectors in the pinned Azure Python 3.14.4 environment | 58 passed and 69 subtests passed with the repository Azure-only offline guard. |
| Architecture and provenance | Architecture ratchet passed on 1,733 files. Ledger passed for 753 governed paths and 116 entries. The inherited-line gate reported 50,003 lines and zero problems. Azure import boundaries and Python 3.11 syntax parsing passed. |
| Wider environment | The previously reproduced GCP `pkg_resources` failure is separate. The full cross-provider gate, live tests, packaging, Actions and deployment were outside these checks. |

## Consolidated independent review and fixes

1. **ARM identity projection:** The platform declarations expect the standard ARM identity fields to be supplied by
   the runtime. Without them, legitimate subscription records become `invalid_arm_id` gaps and lookup of their children
   never starts. The repair preserves `id`, `name`, `type` and `location` in the ARM envelope while keeping
   service projections closed and Graph fields explicitly selected. All six platform fixtures now pass.
2. **Continuation restriction:** The new route rejects changed control values but can accept a continuation that omits
   a fixed control such as Graph `$select` or ARM `$filter`. That can broaden read scope or collect fields beyond
   the approved projection. The repair requires an exact control set before authorization, preserves the encoded cursor
   and keeps partial observations on failure. Synthetic tests cover missing and changed Graph and ARM controls.
3. **Architecture:** `SelectionWalk._service` previously exceeded the cognitive complexity limit. The repair
   extracts collector traversal and parent retention without changing the order, region selection or cancellation contract.

Reviewer-side edits tightened exact parent-scope assertions and fixed fixture packaging. The separate repair author used
only owned Azure code, requirements and tests. No source was removed
from the compatibility adapter and no report identity or exception was migrated. Ticket 49 still gates parent 51/52
acceptance, integration and default selection. Rules 20–25 are the next isolated workstream for reviewed evidence,
subject to separate assignment and each rule ticket's collector dependencies.

## Declared gap dispositions (2027-01-01)

The [runtime catalogue](../../piarun/scan/azure/catalogue.py) declares 70 reads and 22 capability gaps. The table accounts for
all 22 statuses. Optional reads disabled by the caller and runtime denial, malformed responses, unsupported resources and
pagination failures are separate. Existing gap codes still apply to saved reports.

| Gap keys or declarations | Count | Disposition and evidence |
| --- | ---: | --- |
| `aad.group_members` service principals | 1 | Documented Graph v1.0 list limitation. The workaround is outside the approved paged contract. [Graph group members](https://learn.microsoft.com/en-us/graph/api/group-list-members?view=graph-rest-1.0) |
| `aad.group_members` hidden members | 1 | Graph supports the read with `Member.Read.Hidden`. That grant and the visibility contract are outside the approved profile. [Graph group members](https://learn.microsoft.com/en-us/graph/api/group-list-members?view=graph-rest-1.0) |
| `aad.applications`, `aad.service_principals` credential expiry | 2 | Expiry fields exist. The password credential shape includes part of the credential in its hint. A server-side metadata-only projection for these reads has not been approved. [Password credential](https://learn.microsoft.com/en-us/graph/api/resources/passwordcredential?view=graph-rest-1.0) · [Key credential](https://learn.microsoft.com/en-us/graph/api/resources/keycredential?view=graph-rest-1.0) |
| `aad.role_eligibility`, `rbac.assignment_schedules` | 2 | Stable reads exist. Directory PIM and active ARM schedule instances are not implemented in the approved profile. Ordinary role assignments and the separate optional ARM eligibility operation are collected. [Graph eligibility](https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roleeligibilityscheduleinstances?view=graph-rest-1.0) · [ARM schedule instances](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignment-schedule-instances/list-for-scope?view=rest-authorization-2020-10-01) |
| `keyvault.diagnostic_settings`, `loggingmonitoring.subscription_diagnostic_settings`, `loggingmonitoring.resource_diagnostic_settings`, `loggingmonitoring.diagnostic_categories`, `mysqldatabase.diagnostic_settings`, `postgresqldatabase.diagnostic_settings`, `sqldatabase.audit_diagnostic_destinations` | 7 | The reviewed diagnostic-settings contract is preview. Scope, destination and log-delivery proof remain separate. [Azure Monitor diagnostics](https://learn.microsoft.com/en-us/rest/api/monitor/diagnostic-settings/list?view=rest-monitor-2021-05-01-preview) · [API history](https://learn.microsoft.com/en-us/azure/templates/microsoft.insights/change-log/diagnosticsettings) |
| `securitycenter.notification_contacts` | 1 | The contacts list reviewed is preview. A subscription pricing or assessment response does not supply notification policy. [Defender contacts](https://learn.microsoft.com/en-us/rest/api/defenderforcloud/security-contacts/list?view=rest-defenderforcloud-2023-12-01-preview) |
| `securitycenter.resource_plan_coverage` | 1 | Stable pricing GET supports documented resource scopes. The profile only collects subscription plans and scoped assessment data. A supported resource and plan matrix is needed. [Defender pricing](https://learn.microsoft.com/en-us/rest/api/defenderforcloud/pricings/get?view=rest-defenderforcloud-2024-01-01) |
| `loggingmonitoring.action_group_recipients` | 1 | Excluded response can contain credential-bearing callback URLs. Observed alert target IDs remain available. [Platform field decisions](platform-operations.md) |
| `sqldatabase.classic_assessment`, `sqldatabase.legacy_security_alert_policy` | 2 | The classic response families can contain credentials. Safe audit, current threat protection and express configuration are covered independently. [SQL field decisions](platform-operations.md) · [Classic SQL assessment GET](https://learn.microsoft.com/en-us/rest/api/sql/server-vulnerability-assessments/get?view=rest-sql-2025-01-01) |
| `appservice.site_config`, `appservice.slot_config` | 2 | General configuration schemas can contain storage keys and machine keys. Site/slot HTTPS, certificate flags and publishing allow booleans already use separate safe reads. [App Service field decisions](platform-operations.md) |
| `appservice.auth_settings` | 1 | Stable no-secret GETs exist for sites and slots at `2025-05-01`. The current pinned profile has no verified least-privilege grant, safe field manifest or approved workload policy for them. [Site auth GET](https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/get-auth-settings-v-2-without-secrets?view=rest-appservice-2025-05-01) · [Slot auth GET](https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/get-auth-settings-v-2-without-secrets-slot?view=rest-appservice-2025-05-01) |
| `appservice.slot_private_endpoints` | 1 | Stable slot list exists. The site read grant is documented; equivalent scope for the slot route is unverified. [Slot list](https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/get-private-endpoint-connection-list-slot?view=rest-appservice-2025-05-01) · [Web permissions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/web-and-mobile) |

Coverage candidates need the indicated grant, safe projection, approved preview exception, or scope/policy decision before
implementation. The approved stable-only baseline retains the declared gaps, and they remain visible in reports. Missing
evidence does not become a secure result. Key creation times are already collected when available; the outstanding historical
rotation mapping needs an approved threshold and applicability. Those decisions do not change the default 28-rule selection.

### Closure verification

The guarded two-subscription Azure fixture, with the full rule profile and declared optional reads, exercised the 22
dispositions through collection, findings, the tenant report and replay. Each declared gap remained scoped and visible as
unsupported. Affected findings were incomplete or flagged with incomplete evidence. Observed secure Key Vault items still
had incomplete findings because diagnostic settings were unread. The resulting tenant report was incomplete.

## Changed files

- Azure production changes are under `piarun/providers/azure/`: the `collectors/` modules and the Azure-only credential
  and HTTP extension points.
- Tests are `tests/test_pci09a_collector_runtime.py`, `tests/test_pci09a_identity_collectors.py`,
  `tests/pci09a_infrastructure/` and `tests/test_azure_platform_collectors.py`.
- Local provenance is in the seven new collector ledgers and two updated Azure foundation ledgers under
  `docs/pci/ledger/`, and in the operation receipts above.
