# Azure Public control requirements

[Programme charter](../pci-programme/spec.md) · [Coverage and Microsoft service references](coverage.md) · [Permissions](permissions.md) ·
[Historical rule dispositions](legacy-rules.md)

The mappings identify the part of [MCSB v1](https://learn.microsoft.com/en-us/security/benchmark/azure/overview-mcsb-v1)
for which a rule can supply evidence. Levels and scopes are proposed for review. Each collector verifies its API, read permission
and field manifest before a rule can run. Unknown prerequisites and unsupported SKUs have explicit outcomes. A collected observation
does not attest compliance with the entire control.

| Service slice | MCSB v1 controls | Required evidence and proposed level | Applicability and boundary |
| --- | --- | --- | --- |
| [Entra](issues/08-entra-collector.md) | IM-3, IM-6, IM-7, IM-8, PA-1 | **Warning** for a configured Conditional Access exception prohibited by a scoped profile or for application credential expiry beyond an agreed threshold. **Review** guest or service principal privilege context; retain object and policy IDs and exclusions. | Graph permissions and policy types are capabilities. Configured policies give no per-sign-in enforcement evidence. No credential material or sign-in logs. |
| [Azure RBAC](issues/09-rbac-collector.md) | PA-1, PA-2, PA-4, PA-7 | **Danger** for observed high privilege outside profile allowance. **Review** broad custom roles and eligible vs active privileges. Store role, principal, assigned scope and evidence of inheritance. | Record visibility and deny/condition limits. Untracked ancestors or unresolved principals limit effective privilege conclusions. |
| [Network](issues/10-network-collector.md) | NS-1, NS-2, NS-6, NS-8, LT-4 | **Warning** for configured public remote administration or broad inbound access where attachment is known, or missing required VNet flow logs. Keep ranges, priority, attachments and destination. | Configured policy and actual reachability are different evidence. VNet flow logs and historic NSG flow logs have distinct API and rule semantics. |
| [Compute](issues/11-compute-collector.md) | DP-4, DP-5, PV-3, PV-4 | **Warning** for missing encryption at rest or required Trusted Launch settings on an eligible VM. **Review** CMK and extension posture. Keep encryption type, VM eligibility and attachment. | Apply per image/VM/disk capability. Separate SSE, ADE and host encryption. No workload data. |
| [Storage](issues/12-storage-collector.md) | NS-2, IM-8, DP-3, DP-4, DP-5, BR-1 | **Danger** for effective anonymous blob access. **Warning** for non-HTTPS transfer, legacy TLS or missing required recovery. **Review** network bypass, shared-key access and CMK. | Current account and container evidence must agree. Distinguish key age unknown and shared keys disabled. No data-plane permissions. |
| [Key Vault](issues/13-keyvault-collector.md) | NS-2, DP-6, DP-8, PA-7, LT-3 | **Warning** for missing required purge protection or disallowed public access. **Review** access policy vs RBAC and diagnostics. Keep bypass, authorization mode and recovery. | ARM metadata only. Treat legacy attributes and unavailable diagnostic evidence explicitly. |
| [SQL Database](issues/14-sql-collector.md) | NS-2, IM-1, DP-3, DP-4, DP-5, LT-3, PV-5 | **Danger** for observed public exposure with broad applicable admission. **Warning** for absent database TDE, required Entra admin or required audit/Defender assessment. Keep firewall purpose, active policy, scope and TDE/VA mode. | Apply server vs database inheritance and exclude unsupported models. Defender configuration supplies no actual vulnerability-assessment outcome. |
| [PostgreSQL](issues/15-postgresql-collector.md) and [MySQL](issues/16-mysql-collector.md) Flexible | NS-2, DP-3, DP-4, LT-3, LT-6, BR-1 | **Warning** for missing secure transport, unauthorized public access or absent required logging/backup posture. Keep network mode, covered parameters, TLS and backup retention by version/SKU. | Separate service parameter and product versions. Retain historical Single Server semantics independently. |
| [Defender for Cloud](issues/17-defender-collector.md) | LT-1, PV-2, PV-5 | **Warning** for required plan disabled at a verified eligible scope. **Review** selected assessment status with age and source, and verified notification configuration. | Enabled pricing alone gives no protection proof. Unsupported plan/SKU or stale evidence stays distinct. |
| [Azure Monitor](issues/18-monitor-collector.md) | LT-3, LT-4, LT-5, LT-6 | **Warning** for absent required diagnostic category/destination or sensitive activity routing. **Review** retention with verified destination evidence. Preserve scope, category, destination and action group IDs. | A destination gap is distinct from a missing setting. Diagnostic settings List requires a verified supported stable API or separate preview decision. |
| [App Service](issues/19-appservice-collector.md) | NS-2, IM-3, IM-6, DP-3, PV-1, PV-2 | **Warning** for insecure TLS/HTTP, basic publishing allowed or known obsolete runtime. **Review** identity, application auth and client certificates. Store site/slot/SCM scope. | Record unknown when only secret-bearing APIs can supply evidence. Separate site auth and SCM settings and use a dated runtime catalog. |

Manual evidence is required for organizational incident response, authorization reviews, recovery drills and end-to-end security
process validation. Policy/Defender assessments, PIM, sovereign endpoints and additional services are governed by the capability
boundaries in [coverage](coverage.md). No new profile, service or permission is enabled by this record.

## Implemented and blocked coverage (2027-01-01)

The [runtime catalogue and counts](coverage.md#isolated-catalogue-at-the-2027-01-01-checkpoint) reflect the approved isolated releases.
Planned targets below may require an evidence or policy decision. Missing, denied or incomplete evidence remains an unknown outcome
or a collection gap. Owner-approved Key Vault defaults apply only to the documented settings of a vault that was read.

| Requirement | Isolated coverage and remaining evidence |
| --- | --- |
| Conditional Access exclusions within required scope | Policy rule for named policies. No per-sign-in enforcement. |
| Application credential lifetime policy | Blocked on an approved safe credential-expiry response projection and profile. |
| Guest or service-principal privilege review | Policy rule for named directory role templates. Unresolved principals limit attribution. |
| Observed administrator assignment outside allowance | Policy rule for named ARM roles and allowed assignments. |
| Standing or broad custom role access review | Default broad custom-role review; optional assignment eligibility rule. PIM and effective permissions remain gaps. |
| Applicable broad inbound and remote administration | Default broad and TCP checks; optional UDP selector. Findings describe configured admission. |
| Required VNet flow logging | Policy rule for named VNet IDs. The target and enabled state are checked; delivery is outside its evidence. |
| Unencrypted managed disk or profile CMK | Policy CMK check for named disks. General unencrypted disk, ADE and host-encryption coverage remains separate. |
| Eligible VM missing Trusted Launch settings | Policy rule for named eligible VMs. |
| Effective anonymous blobs | Default rule joins account and container read evidence. |
| Storage HTTPS/TLS or encryption profile | Default HTTPS rule; TLS floor and CMK require profile policy. |
| Shared-key and account bypass review | Policy rules for shared keys and trusted-service bypass. The collector retains reported key creation times. A rotation rule needs an agreed threshold and applicability. |
| Required storage recovery | Policy rules for Blob/container soft delete, versioning and restore. |
| Vault recovery and public access configuration | Default purge-protection and broad network access rules with approved documented defaults. |
| Vault authorization and logging review | Default authorization-mode review. Diagnostic settings and delivery remain blocked. |
| SQL effective exposure and modern identity | Default public firewall, Azure-services exception and Entra admin rules. Entra-only requires policy. |
| SQL database TDE and protector profile | Default database TDE. Named CMK protector requirements are policy-specific. |
| SQL audit and VA posture | Default server/database audit, threat protection and express VA. Safe classic settings, destination and retention evidence are open. |
| Flexible Server TLS and network | Default secure transport and firewall checks for both engines. Specific TLS floors and delegated private mode require policy. |
| Flexible Server logging and recovery | Policy configuration and backup checks. Diagnostic export and delivery remain explicit gaps. |
| Required Defender plan and assessment freshness | Policy selection and freshness checks. Plan defaults and safe contact evidence remain out of scope. |
| Diagnostic categories, alerts and retention | Default alert target reference. Scoped required alerts and legacy retention require policy. Diagnostic destination evidence is open. |
| Web/slot transport and publishing state | Default HTTPS and basic FTP/SCM publishing checks cover sites and slots. TLS minimums and broader publishing transport configuration remain open. |
| Web workload identity, auth and runtime review | Named workload identity and public network policies. Site/slot certificate flags are collected; a workload certificate policy is pending. Auth still needs a verified read grant and approved policy. Runtime evidence and its dated catalogue remain blocked. |

## Rule-level targets and read operations

The following are acceptance targets for the named collector and rule tickets. The operation families are allowlist candidates from
the [permissions matrix](permissions.md), pending per-service response/role fixtures. Rule labels are requirements, not new public
IDs. Each label also inherits the product baseline and exclusions for its service in the [coverage matrix](coverage.md).

| Requirement | Control and level | Read evidence and ticket |
| --- | --- | --- |
| Conditional Access exclusions within required scope | IM-6, IM-7 · Warning | Graph v1.0 identity Conditional Access policy List with enabled mode, target roles/users and exclusions. [08](issues/08-entra-collector.md), [20](issues/20-identity-network-rules.md) |
| Application credential lifetime policy | IM-3, IM-8 · Warning | Graph v1.0 applications/service principals List with approved expiry metadata only. [08](issues/08-entra-collector.md), [20](issues/20-identity-network-rules.md) |
| Guest or service-principal privilege review | PA-1, PA-4 · Review | Graph v1.0 users/service principals and directory role assignments List with object IDs and role scopes. [08](issues/08-entra-collector.md), [20](issues/20-identity-network-rules.md) |
| Observed administrator assignment outside allowance | PA-1, PA-7 · Danger | ARM Authorization roleAssignments and roleDefinitions List, principal type, actions, exclusions and assignment scope. [09](issues/09-rbac-collector.md), [20](issues/20-identity-network-rules.md) |
| Standing or broad custom role access review | PA-2, PA-7 · Review | Same ARM role/assignment evidence, plus supported eligibility and condition/deny reads only when available. [09](issues/09-rbac-collector.md), [20](issues/20-identity-network-rules.md) |
| Applicable broad inbound and remote administration | NS-1, NS-2, NS-6, NS-8 · Warning | ARM Network NSGs, NICs, VNets/subnets and public IPs, covering attachment, address, protocol and priority. [10](issues/10-network-collector.md), [20](issues/20-identity-network-rules.md) |
| Required VNet flow logging | LT-4 · Warning | ARM Network Watcher flow logs and target VNet/destination references. [10](issues/10-network-collector.md), [20](issues/20-identity-network-rules.md) |
| Unencrypted managed disk or profile CMK | DP-4 · Warning, DP-5 · Review | ARM Compute disks/VM storage profiles and disk encryption-set links. [11](issues/11-compute-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Eligible VM missing Trusted Launch settings | PV-3, PV-4 · Warning | ARM Compute VM security profile, image eligibility and security type. [11](issues/11-compute-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Effective anonymous blobs | NS-2 · Danger | ARM Storage account and blob container control-plane access flags. [12](issues/12-storage-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Storage HTTPS/TLS or encryption profile | DP-3 · Warning, DP-5 · Review | ARM Storage account HTTPS-only, minimum TLS and key source fields. [12](issues/12-storage-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Shared-key and account bypass review | IM-8, NS-2 · Review | ARM Storage account shared-key eligibility, account network rules and approved key-age metadata. [12](issues/12-storage-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Required storage recovery | BR-1 · Warning | ARM Storage Blob service recovery, deletion retention and versioning configuration. [12](issues/12-storage-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Vault recovery and public access configuration | DP-8, NS-2 · Warning | ARM Key Vault vault Get/List recovery, purge protection, network access and private endpoints. [13](issues/13-keyvault-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| Vault authorization and logging review | PA-7, LT-3 · Review | ARM Key Vault RBAC/policy metadata and Azure Monitor diagnostics with destination visibility. [13](issues/13-keyvault-collector.md), [21](issues/21-compute-storage-vault-rules.md) |
| SQL effective exposure and modern identity | NS-2 · Danger, IM-1 · Warning | ARM SQL server/firewall/Entra admin reads, including Azure service firewall exception and public mode. [14](issues/14-sql-collector.md), [22](issues/22-sql-rules.md) |
| SQL database TDE and protector profile | DP-4 · Warning, DP-5 · Review | ARM SQL database transparentDataEncryption and server encryptionProtector settings. [14](issues/14-sql-collector.md), [22](issues/22-sql-rules.md) |
| SQL audit and VA posture | LT-3, PV-5 · Warning | ARM SQL auditing policies, documented safe Defender plan and express/classic VA configuration reads. [14](issues/14-sql-collector.md), [22](issues/22-sql-rules.md) |
| Flexible Server TLS and network | DP-3, NS-2 · Warning | ARM PostgreSQL/MySQL Flexible Server models and safe firewall and parameter reads, independently verified per service. [15](issues/15-postgresql-collector.md), [16](issues/16-mysql-collector.md), [23](issues/23-flexible-database-rules.md) |
| Flexible Server logging and recovery | LT-3, LT-6, BR-1 · Warning | ARM Flexible Server safe backup fields and Azure Monitor selected categories/destinations. [15](issues/15-postgresql-collector.md), [16](issues/16-mysql-collector.md), [23](issues/23-flexible-database-rules.md) |
| Required Defender plan and assessment freshness | LT-1 · Warning, PV-2, PV-5 · Review | ARM Microsoft.Security pricings and safe assessment status, with scope, plan type and observed time. [17](issues/17-defender-collector.md), [24](issues/24-monitor-defender-rules.md) |
| Diagnostic categories, alerts and retention | LT-3, LT-4, LT-5 · Warning, LT-6 · Review | ARM Microsoft.Insights diagnostic categories/settings, Activity Log alert conditions and action group metadata; verify actual destination for retention. [18](issues/18-monitor-collector.md), [24](issues/24-monitor-defender-rules.md) |
| Web/slot transport and publishing state | NS-2, DP-3 · Warning | ARM Microsoft.Web sites and slots; approved response projection for TLS/HTTPS, public access and publishing authentication state. [19](issues/19-appservice-collector.md), [25](issues/25-appservice-rules.md) |
| Web workload identity, auth and runtime review | IM-3, IM-6 · Review, PV-1, PV-2 · Warning for obsolete runtime | ARM Web safe site/slot configuration, identity and supported runtime catalog. [19](issues/19-appservice-collector.md), [25](issues/25-appservice-rules.md) |
