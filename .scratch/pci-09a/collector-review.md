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

## Changed files

- Azure production changes are under `piarun/providers/azure/`: the `collectors/` modules and the Azure-only credential
  and HTTP extension points.
- Tests are `tests/test_pci09a_collector_runtime.py`, `tests/test_pci09a_identity_collectors.py`,
  `tests/pci09a_infrastructure/` and `tests/test_azure_platform_collectors.py`.
- Local provenance is in the seven new collector ledgers and two updated Azure foundation ledgers under
  `docs/pci/ledger/`, and in the operation receipts above.
