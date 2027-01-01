# Azure CSPM coverage and control mappings

[Spec](spec.md) · [Programme charter](../pci-programme/spec.md) · [Legacy rule crosswalk](legacy-rules.md)

Use the [Microsoft Cloud Security Benchmark v1](https://learn.microsoft.com/en-us/security/benchmark/azure/overview-mcsb-v1) and the
applicable Azure security baselines. Where a baseline is marked historical, confirm the proposed evidence in current product guidance
and document the delta. Microsoft lists [MCSB v2 as preview](https://learn.microsoft.com/en-us/security/benchmark/azure/overview). Track
preview additions separately from the supported profile. The family codes below are mapping candidates at planning resolution. Ticket
02 records exact control IDs and versions per rule, Microsoft source, applicability and evidence limits. Measure coverage against the
approved control and service matrix and record deferred or manually assessable controls. A target count does not substitute for evidence.
The [control requirements](control-requirements.md) map proposed rules to specific MCSB v1 IDs and required evidence.
The [isolated collector review](collector-review.md) records the verified read scope and explicit unsupported operations.

| Service and existing observable surface | Modern scope proposed for PCI-09A and example evidence | MCSB families and Microsoft references |
| --- | --- | --- |
| Entra and Azure RBAC (`aad`, `rbac`): guests, group creation, role configuration; group, application, user and principal metadata | Graph v1.0; privileged directory/ARM assignments, role definitions and scope inheritance, guest and application consent posture, credential expiry metadata if safely returned, Conditional Access policy state and exclusions as opt-in. Preserve principal IDs, role scope and reason for unresolved principal. Record PIM eligibility and MFA evidence availability separately from effective/enforced access. | IM, PA, AM; [Graph authorization policy](https://learn.microsoft.com/en-us/graph/api/authorizationpolicy-get), [Conditional Access policies](https://learn.microsoft.com/en-us/graph/api/conditionalaccessroot-list-policies), [Graph directory roles](https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roleassignments), [Management groups](https://learn.microsoft.com/en-us/azure/governance/management-groups/overview) |
| Network (`network`): NSG inbound rules and Network Watcher; subnet, NIC and ASG inventory | Correlate NSG priority, direction, protocol, ranges, selectors, subnet/NIC attachment, public IP association, private endpoints, and route context. Account for IPv6 and service tags without assuming universal reachability. Add VNet flow log posture and destination references where available. | NS, LT; [Virtual Network baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/virtual-network-security-baseline), [NSG flow logs migration](https://learn.microsoft.com/en-us/azure/network-watcher/nsg-flow-logs-overview) |
| VM (`virtualmachines`): disks/snapshots/images, extension names, disk configuration | Preserve inventory and scoped encryption evidence (SSE vs encryption at host vs ADE, platform- vs customer-managed). Evaluate Trusted Launch, Secure Boot and vTPM where eligible, public attachment and target image context. VM scale set and backup coverage have separate scope decisions. | DP, NS, ES, PV; [VM baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/virtual-machines-windows-virtual-machines-security-baseline), [Trusted Launch](https://learn.microsoft.com/en-us/azure/virtual-machines/trusted-launch) |
| Storage (`storageaccounts`): HTTPS, public access, container visibility, encryption, key rotation proxy, recovery | Storage/Blob ARM only. Evidence for TLS floor, shared-key access, anonymous access at account/container, network default and bypasses, private endpoint references, CMK applicability, soft delete and retention/versioning status. Distinguish configured policy from actual service exposure. | DP, NS, IM, BR; [Storage baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/storage-security-baseline), [Secure Storage](https://learn.microsoft.com/en-us/azure/storage/common/secure-storage) |
| Key Vault (`keyvault`): recoverability, RBAC, network | Management metadata gives soft delete/purge protection, access model and policy principal IDs, public access, bypass/default actions, private endpoint links and diagnostic coverage. No key, certificate or secret values. | DP, NS, PA, LT, BR; [Key Vault baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/key-vault-security-baseline), [Secure Key Vault](https://learn.microsoft.com/en-us/azure/key-vault/general/secure-key-vault) |
| Azure SQL DB (`sqldatabase)): server/db audit, SQL Defender legacy policies, admins, firewall, TDE and assessment | Confirm public network/private access and TLS, firewall ranges and Azure-services exception, Entra administrator and Entra-only mode, TDE/CMK state, effective audit and supported diagnostics, Defender for SQL and vulnerability assessment mode. Preserve server/database hierarchy and reasons for inherited/default policy where observed. | NS, IM, DP, LT, PV; [SQL baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/sql-database-security-baseline), [Defender for SQL](https://learn.microsoft.com/en-us/azure/azure-sql/database/azure-defender-for-sql) |
| PostgreSQL and MySQL (`postgresqldatabase`, `mysqldatabase`): Single Server collections and TLS/firewall/log configuration | Flexible Server collection: public versus private networking, validated firewall behavior, TLS and version, supported parameters, encryption, backup retention and diagnostic export. Use service-specific defaults and evidence. Scoped historical Single Server records stay readable. | NS, DP, LT, BR; [PostgreSQL Flexible baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/azure-database-for-postgresql-flexible-server-security-baseline), [PostgreSQL logging](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/howto-configure-and-access-logs), [MySQL Flexible guidance](https://learn.microsoft.com/en-us/azure/mysql/flexible-server/security-overview) |
| Defender for Cloud and Monitor (`securitycenter`, `loggingmonitoring`): classic plan/contact/integration and alert/log profile inventory | Scoped plan, subplan, enabled protections, assessed/not assessed and contact notification metadata; Azure Monitor subscription/activity diagnostic categories, selected resource diagnostics with destination IDs, applicable alert conditions and action group references. Track plan availability, source provenance and stale recommendations. Distinguish legacy MMA from current per-plan agent/agentless/data collection capability. | LT, PV, IR; [Defender baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/microsoft-defender-for-cloud-security-baseline), [Azure Monitor baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/azure-monitor-security-baseline), [Defender pricing API](https://learn.microsoft.com/en-us/rest/api/defenderforcloud/pricings/list), [MMA deprecation](https://learn.microsoft.com/en-us/azure/defender-for-cloud/faq-data-collection-agents), [Azure Monitor diagnostics](https://learn.microsoft.com/en-us/azure/azure-monitor/platform/diagnostic-settings) |
| App Service (`appservice`): web app HTTPS/TLS, FTP, managed identity, client certificates, auth and runtime | Main site and reviewed slot surfaces; explicit scoping for SCM endpoint, access restrictions, public/private metadata, TLS/HTTPS, FTPS/basic publishing authentication state, identity and dated runtime support. App authentication and client certificates depend on workload requirements and safe evidence. Separate Functions and other hosting types. | NS, IM, DP, PV; [App Service baseline](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/app-service-security-baseline), [App Service TLS](https://learn.microsoft.com/en-us/azure/app-service/overview-tls), [App Service configuration REST](https://learn.microsoft.com/en-us/rest/api/appservice/web-apps/get-configuration) |

## Isolated catalogue at the 2027-01-01 checkpoint

The runtime registers 64 distinct independently authored rules with all policy inputs supplied. It registers 28 with the baseline
profile (2 review, 23 warning, 3 danger). The remaining 36 require explicit programmatic policy inputs. The opt-in Azure command uses the baseline
profile and applies service selection. The compatibility command still uses the historical Azure ruleset.

| Child ticket | Baseline | Explicit policy | Total |
| --- | ---: | ---: | ---: |
| 20 | 3 | 6 | 9 |
| 21 | 5 | 10 | 15 |
| 22 | 10 | 2 | 12 |
| 23 | 6 | 12 | 18 |
| 24 | 1 | 4 | 5 |
| 25 | 3 | 2 | 5 |
| Total | 28 | 36 | 64 |

The [runtime catalogue](../../piarun/rules/azure/__init__.py) defines the enabled set and profile switches. The
[rule requirements](control-requirements.md#rule-level-targets-and-read-operations) record evidence limits. The
[historical crosswalk](legacy-rules.md#current-dispositions) classifies all 81 historical IDs separately. The modern list includes
different subjects and checks, so these two inventories have different totals.

The [independent review](issues/29-independent-review.md) confirmed 81 historical IDs and the 64-rule catalogue.
The latest comparisons confirmed distinct SQL Entra administrator and Storage Blob retention behavior without changing
historical exception associations. The [collector gap dispositions](collector-review.md#declared-gap-dispositions-2027-01-01)
separate provider limitations, safe-evidence requirements and supported operations outside the approved profile.

## Rule inventory and policy activation

The opt-in baseline uses `AzureProfile()`. For programmatic activation, build a typed
[`AzureProfile`](../../piarun/rules/azure/__init__.py) with the fields below and call `rules(profile)`.
Pass the returned tuple to [`AssessmentRequest.rules`](../../piarun/scan/azure/assessment.py) for collection/assessment and
to [`replay(..., rules=...)`](../../piarun/scan/azure/replay.py) to evaluate saved evidence with the same policy.
An activation field controls rule registration. Assessment still requires evidence for the selected resource and service.

### Baseline rules

| Service | Rule IDs |
| --- | --- |
| `rbac` | `azure.rbac.custom-role-global-grant` |
| `network` | `azure.network.public-broad-nsg-rule`, `azure.network.public-nsg-admin-tcp` |
| `storageaccounts` | `azure.storage.non-https-transfer-allowed`, `azure.storage.anonymous-blob-container` |
| `keyvault` | `azure.key-vault.purge-protection-disabled`, `azure.key-vault.broad-public-network-access`, `azure.key-vault.legacy-authorization-mode` |
| `sqldatabase` | `azure.sql.broad-public-firewall-range`, `azure.sql.azure-services-firewall-exception`, `azure.sql.entra-administrator-missing`, `azure.sql.database-tde-disabled`, `azure.sql.server-audit-disabled`, `azure.sql.server-threat-protection-disabled`, `azure.sql.server-express-assessment-disabled`, `azure.sql.database-audit-disabled`, `azure.sql.database-threat-protection-disabled`, `azure.sql.database-express-assessment-disabled` |
| `postgresqldatabase` | `azure.postgresql.secure-transport-not-required`, `azure.postgresql.broad-public-firewall-range`, `azure.postgresql.azure-services-firewall-exception` |
| `mysqldatabase` | `azure.mysql.secure-transport-not-required`, `azure.mysql.broad-public-firewall-range`, `azure.mysql.azure-services-firewall-exception` |
| `loggingmonitoring` | `azure.monitor.activity-log-alert-target-missing` |
| `appservice` | `azure.app-service.https-only-disabled`, `azure.app-service.basic-ftp-publishing-allowed`, `azure.app-service.basic-scm-publishing-allowed` |

### Policy-dependent rules

The field paths are relative to `AzureProfile`. The named ID sets, selectors and alert requirements must be nonempty when
required, durations and TLS thresholds must pass their typed validation, and feature switches must be enabled.

| Rule ID | Activation field |
| --- | --- |
| `azure.entra.conditional-access-exclusion` | `identity.conditional_access_policy_ids` |
| `azure.entra.privileged-principal-context` | `identity.directory_role_template_ids` |
| `azure.rbac.privileged-active-assignment` | `identity.privileged_arm_role_ids` |
| `azure.rbac.privileged-eligible-assignment` | `identity.privileged_arm_role_ids` |
| `azure.network.public-nsg-admin-udp` | `infrastructure.network.udp_admin_ports` |
| `azure.network.required-vnet-flow-log` | `infrastructure.network.required_vnet_flow_log_ids` |
| `azure.compute.managed-disk-cmk-required` | `infrastructure.compute.cmk_disk_ids` |
| `azure.compute.trusted-launch-required` | `infrastructure.compute.trusted_launch_vm_ids` |
| `azure.storage.minimum-tls-below-profile` | `infrastructure.blob_storage.minimum_tls_version` |
| `azure.storage.customer-managed-key-required` | `infrastructure.blob_storage.require_cmk` |
| `azure.storage.shared-key-allowed` | `infrastructure.blob_storage.disallow_shared_key` |
| `azure.storage.trusted-services-network-bypass` | `infrastructure.blob_storage.disallow_trusted_services_bypass` |
| `azure.storage.blob-soft-delete-required` | `infrastructure.blob_recovery.blob_soft_delete_days` |
| `azure.storage.container-soft-delete-required` | `infrastructure.blob_recovery.container_soft_delete_days` |
| `azure.storage.blob-versioning-required` | `infrastructure.blob_recovery.require_blob_versioning` |
| `azure.storage.blob-restore-required` | `infrastructure.blob_recovery.point_in_time_restore_days` |
| `azure.sql.entra-only-authentication-required` | `databases.sql.require_entra_only` |
| `azure.sql.customer-managed-protector-required` | `databases.sql.require_server_cmk` |
| `azure.postgresql.tls-below-profile` | `databases.postgresql.transport.minimum_tls_version` |
| `azure.postgresql.logging-setting-disabled` | `databases.postgresql.transport.require_logging` |
| `azure.postgresql.delegated-private-mode-required` | `databases.postgresql.posture.require_delegated_private_mode` |
| `azure.postgresql.customer-managed-key-required` | `databases.postgresql.posture.require_cmk` |
| `azure.postgresql.backup-retention-below-profile` | `databases.postgresql.posture.minimum_backup_days` |
| `azure.postgresql.geo-redundant-backup-required` | `databases.postgresql.posture.require_geo_redundant_backup` |
| `azure.mysql.tls-below-profile` | `databases.mysql.transport.minimum_tls_version` |
| `azure.mysql.logging-setting-disabled` | `databases.mysql.transport.require_logging` |
| `azure.mysql.delegated-private-mode-required` | `databases.mysql.posture.require_delegated_private_mode` |
| `azure.mysql.customer-managed-key-required` | `databases.mysql.posture.require_cmk` |
| `azure.mysql.backup-retention-below-profile` | `databases.mysql.posture.minimum_backup_days` |
| `azure.mysql.geo-redundant-backup-required` | `databases.mysql.posture.require_geo_redundant_backup` |
| `azure.defender.pricing-plan-required` | `platform.defender.required_pricing_ids` |
| `azure.defender.scoped-assessment-unhealthy` | `platform.defender.assessments` |
| `azure.monitor.required-activity-log-alert` | `platform.monitor.activity_alerts` |
| `azure.monitor.legacy-log-profile-retention-below-profile` | `platform.monitor.legacy_minimum_retention_days` |
| `azure.app-service.managed-identity-required` | `platform.web.managed_identity_required_ids` |
| `azure.app-service.public-network-required-disabled` | `platform.web.public_network_disabled_ids` |

Additional required evidence uses [`CollectorOptions.enabled`](../../piarun/providers/azure/collectors/provider.py).
Conditional Access needs `aad.conditional_access`, directory privilege context needs `aad.role_assignments` and
`aad.role_definitions`, and eligible ARM assignments need `rbac.eligible_assignments`. An opt-in grant and rule
activation are separate inputs. Evidence that was not collected remains a gap during replay.

The [opt-in command](../../ScoutSuite/bridge/azure_cli.py) uses the baseline for both collection and replay.
It rejects a non-default `--ruleset` and has no end-user profile file, policy flag or optional-read selector.
Reports record declared reads and results but do not capture a reusable policy configuration. A versioned,
validated user profile for consistent assessment and replay is a [follow-up proposal](issues/32-follow-up-scope.md#user-facing-azure-policy-proposal).
The accepted isolated criteria cover the callable catalogue and opt-in baseline. Artifact acceptance remains pending.

## Changed and historical coverage

- Single Server service lifecycle moves the modern database rules to Flexible Server. Same objectives, such as TLS or logging, often
  have different evidence and semantics. Retire only the old product-specific rules after checking the exact SKU/API, with history
  and exceptions preserved. [MySQL lifecycle](https://learn.microsoft.com/en-us/lifecycle/products/azure-database-for-mysql-single-server) ·
  [PostgreSQL retirement](https://azure.microsoft.com/en-us/updates?id=azure-database-for-postgresql-single-server-will-be-retired-migrate-to-flexible-server-by-28-march-2025)
- Replace legacy log profile evidence with subscription diagnostics after testing categories and destinations. NSG flow logs are
  themselves on a retirement path; Network Watcher existence is a separate narrow observation. Replace the legacy MMA auto-provisioning
  rule with reviewed plan-specific coverage. MCAS and WDATP historical settings need endpoint and replacement validation before
  retirement. Keep historical IDs and separate outcomes when semantics change.
  [Legacy log profiles](https://learn.microsoft.com/en-us/troubleshoot/azure/azure-monitor/activity-logs/config-export/configure-diagnostic-settings-legacy-log-profiles) ·
  [Defender monitoring agent guidance](https://learn.microsoft.com/en-us/azure/defender-for-cloud/auto-deploy-azure-monitoring-agent)
- Enterprise-specific requirements (e.g. CMK for every disk, prescribed logging retention, mTLS everywhere and post-incident procedures)
  need a versioned profile or manual review. Any finding based on an Azure Policy state must distinguish policy assignment, exemption,
  evaluator evidence and freshness. Organization process controls (e.g. IR exercises, recovery testing and formal compliance
  attestation) require evidence beyond these APIs and remain manual.

## Follow-up candidates, separately scoped

| Candidate | Why it matters | Decision before work |
| --- | --- | --- |
| Azure Policy assignments, exemptions and compliance states; management groups across the estate | Explain baseline drift and incomplete subscription visibility. | Minimal read scopes, bounded inventory, tenant/management-group boundary, data retention and whether account enrollment is needed. Basic named ancestor context stays in foundation/RBAC. |
| AKS ARM posture, ACR, Container Apps and Functions | Public API/registry exposure, identity and configuration visibility. | Decide Azure ARM evidence only. AKS Kubernetes API, workload and cluster security checks stay with ticket 58. Agree Function/Container Apps data exclusion before collection. |
| Application Gateway/WAF, Front Door, Firewall, Load Balancer, Bastion, DNS | Improve perimeter context and coverage of formerly private/public gaps. | Decide public replacements per service from Microsoft requirements; do not make availability claims based on absent private implementations. |
| Cosmos DB, managed Redis, MariaDB successor decisions, SQL Managed Instance, Synapse, Data Factory | New data protection, identity and network surfaces. | Define actual service priorities, approved diagnostic metadata and modern API scope per service. |
| Backup/Recovery vaults and VM scale sets, Defender vulnerability/agent evidence, Azure AI services, API Management | Extend resilience, endpoint and emerging service visibility. | Separate cost/permissions and baseline decisions. Capture safe status only; no workload data, vulnerability reproduction, inventory probes or preview-only dependence. |
| Sovereign clouds, PIM, Azure Resource Graph expansion, Defender posture subscriptions | Make visibility practical in selected deployments. | Require requests based on observed need, documented availability, endpoints, permissions and offline fixtures. Live verification would need separate authorization. |

[Follow-up decision ticket](issues/32-follow-up-scope.md) records priorities, sources and exclusions as backlog proposals.
