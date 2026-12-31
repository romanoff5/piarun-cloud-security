# Legacy Azure rule crosswalk

[Spec](spec.md) · [Programme charter](../pci-programme/spec.md) · [Modern coverage and missing controls](coverage.md)

Inventory at the [reviewed commit](spec.md) includes all 81 finding IDs, three shared conditions, four historical profiles and a filters
file. This is a reviewer record; independent writers receive approved behavior requirements, public identifiers and independently
specified examples. Dispositions are proposed, with no verified exception alias or final retirement here.

- **E** (11) — potential equivalent. Validate subject, applicability, arguments, item identity, evidence and outcomes before reusing the ID or aliasing any exception.
- **C** (57) — likely semantic change, profile-dependent requirement or replacement needed. Use a distinct version/ID when scope, flagged behavior or evidence changes.
- **R** (13) — historical-only candidate. Preserve display and exception history, verify retirement per cloud/SKU, and report any replacement separately.
- New controls and gaps without a legacy rule appear in the [coverage matrix](coverage.md) with planned service scope and Microsoft references.

> **Since 2026-12-31** the three CIS rulesets no longer exist (E-91, [ticket 116](../pci-01r/issues/116-old-cis-versions.md)). A scan that names one ends with an
> error. This page describes the reviewed commit. All 81 rules are still there.

Profile column order is default / CIS 1.0.0 / CIS 1.1.0 / CIS 1.2.0. Entries show enabled levels or “off” as stored, and “—” means
absent from that profile. These are stored profile entries, not an asserted current CIS mapping or counts of argument-expanded findings.
In that order the baseline files have 81/78, 30/30, 4/4 and 47/45 listed/enabled rule entries. The filters file has no rule entries.
Keep the historical profile files and mapping evidence in the compatibility route; independently specified replacements need evidence of
enabled rules, variants, arguments and levels. The three historical network conditions `allow-tcp`, `allow-udp` and
`exposed-to-the-internet` must be covered by independent traffic selection requirements and their own boundary cases.

## Argument-expanded compatibility surface

The existing offline reader loads 84, 31, 4 and 50 effective rules for default, CIS 1.0.0, CIS 1.1.0 and CIS 1.2.0 respectively,
with 14, 7, 0 and 8 argument-bearing entries. These are stored historical choices, without an assertion of current compliance
or approval to migrate exceptions. Groups below list every effective argument-bearing identity across these four profiles.

| Effective IDs | Arguments and profile scope | Disposition |
| --- | --- | --- |
| `network-security-groups-rule-inbound-RDP`, `network-security-groups-rule-inbound-SSH` | TCP selectors 3389 and 22 in default and CIS 1.0.0. | Changed candidate. Keep both historical IDs and check selector, priority and attachment semantics separately. |
| `create_update_NSG_exist`, `delete_NSG_exist` | Historical Activity Log arguments for NSG create/update (5.2.2) and deletion (5.2.3), default and CIS 1.2.0. | Changed candidates. Verify current ARM Network operation families, event category and notification route. |
| `create_update_NSG_rule_exist`, `delete_NSG_rule_exist` | NSG rule create/update (5.2.4) and deletion (5.2.5), default and CIS 1.2.0. | Changed candidates. Preserve NSG vs rule target and test independently. |
| `create_delete_firewall_rule_exist` | SQL firewall rule write/delete (5.2.8), default and CIS 1.2.0. | Changed candidate. Verify current SQL firewall event coverage. |
| `create_update_security_solution_exist`, `delete_security_solution_exist` | Security solution create/update (5.2.6) and deletion (5.2.7), default and CIS 1.2.0. | Changed candidates. Verify modern Defender event semantics and destination before any alias. |
| `sqldatabase-databases-auditing-low-retention`, `sqldatabase-databases-threat-detection-low-retention`, `sqldatabase-servers-auditing-low-retention`, `sqldatabase-servers-threat-detection-low-retention` | 90 days in default and CIS 1.0.0. CIS 1.2.0 enables only the database threat detection variant with this threshold. | Changed candidates. Distinguish database and server policy, configured retention and destination, and legacy assessment modes. |
| `storageaccount-access-keys-not-rotated` | 90 days in default and CIS 1.0.0. | Changed candidate. Require safe evidence, explicit shared-key state and verified ID semantics. |

For the historic NSG conditions, a TCP-only selector excludes a UDP-only rule and vice versa. A wildcard protocol includes either
under its own matching semantics. Public source candidates distinguish universal IPv4/IPv6 ranges, named service tags and scoped
CIDRs. Missing source or protocol evidence is unknown. A syntactically matching deny or a shadowed allow is not established
exposure. [Ticket 20](issues/20-identity-network-rules.md) keeps these boundary cases and any behavior differences in its evidence.

| Historical rule ID | Proposed disposition | Stored profile levels | Ticket | Decision and evidence to verify |
| --- | --- | --- | --- | --- |
| `aad-guest-users` | C | warning / — / — / — | [20](issues/20-identity-network-rules.md) | Guest identity is context; prove risk from scoped privilege or review criteria. |
| `aad-users-create-security-groups-disabled` | E | danger / — / — / danger | [20](issues/20-identity-network-rules.md) | Verify v1.0 authorization policy value, tenant scope and missing-field behavior. |
| `network-security-groups-rule-inbound-internet-all` | C | danger / — / — / — | [20](issues/20-identity-network-rules.md) | Model direction, priority, ranges, selectors and applicable attachment. |
| `network-security-groups-rule-inbound-service-mssql` | C | warning / warning / — / — | [20](issues/20-identity-network-rules.md) | Review argument expansion and contextual exposure. |
| `network-security-groups-rule-inbound-service-udp` | C | warning / — / — / warning | [20](issues/20-identity-network-rules.md) | Review UDP/range matching and attachment; preserve argument IDs in compatibility. |
| `network-security-groups-rule-inbound-service` | C | warning/warning / warning/warning / — / — | [20](issues/20-identity-network-rules.md) | Review TCP/range matching, service tags and IPv6; distinguish configuration from reachability. |
| `network-watcher-not-enabled` | E | warning / warning / — / — | [20](issues/20-identity-network-rules.md) | Retain narrow subscription observation; verify Region scoping and missing inventory. |
| `network-watcher-not-provisioned` | E | warning / warning / — / — | [20](issues/20-identity-network-rules.md) | Verify provisioning-state semantics and missing state. |
| `rbac-administering-resource-locks-assigned` | C | danger / — / — / danger | [20](issues/20-identity-network-rules.md) | Review observed actions, exclusions, assignment scope and conditional access; keep as context if appropriate. |
| `rbac-custom-subscription-owner-role-not-allowed` | C | danger / — / — / danger | [20](issues/20-identity-network-rules.md) | Use effective definition shape and assigned scope; model custom roles and documented exclusions. |
| `storageaccount-access-keys-not-rotated` | C | warning / warning / — / — | [21](issues/21-compute-storage-vault-rules.md) | Use approved key creation/rotation metadata only, distinguishing disabled shared key access. |
| `storageaccount-account-allowing-clear-text` | E | warning / warning / — / — | [21](issues/21-compute-storage-vault-rules.md) | Verify the same HTTPS-only property; separate TLS floor. |
| `storageaccount-encrypted-not-customer-managed` | C | warning / — / — / warning | [21](issues/21-compute-storage-vault-rules.md) | CMK requirement belongs to a scoped profile; preserve platform vs customer managed evidence. |
| `storageaccount-public-blob-container` | C | danger / danger / — / — | [21](issues/21-compute-storage-vault-rules.md) | Distinguish configured container access and effective account-level blocking. |
| `storageaccount-public-traffic-allowed` | C | warning / — / — / — | [21](issues/21-compute-storage-vault-rules.md) | Combine public access, network default and scope; test private endpoint coexistence. |
| `storageaccount-soft-delete-enabled` | E | warning / — / — / warning | [21](issues/21-compute-storage-vault-rules.md) | Verify the actual historical condition on blob soft delete; separate retention/container recovery. |
| `storageaccount-trusted-microsoft-services` | C | warning / — / — / — | [21](issues/21-compute-storage-vault-rules.md) | Treat Azure-service bypass in observed network context and profile. |
| `keyvault-not-recoverable` | E | warning / — / — / warning | [21](issues/21-compute-storage-vault-rules.md) | Verify recovery and purge-protection inputs and absent-field meaning. |
| `keyvault-public-traffic-allowed` | C | warning / — / — / — | [21](issues/21-compute-storage-vault-rules.md) | Separate public endpoint access, default ACL and bypass; preserve role of private endpoints. |
| `keyvault-rbac-authorization-disabled` | E | warning / — / — / — | [21](issues/21-compute-storage-vault-rules.md) | Verify same authorization flag; distinguish legacy access policies. |
| `virtual-machines-disk-encryption` | C | warning / warning / — / — | [21](issues/21-compute-storage-vault-rules.md) | Differentiate Azure Disk Encryption, SSE and encryption at host. |
| `virtual-machines-extensions-installed` | C | warning / warning / — / — | [21](issues/21-compute-storage-vault-rules.md) | Record extension identity as inventory/review; blanket presence does not establish a posture issue. |
| `virtual-machines-managed-disks` | E | warning / — / — / warning | [21](issues/21-compute-storage-vault-rules.md) | Verify storage model for the same eligible VM and disk types. |
| `virtual-machines-os-data-encrypted-cmk` | C | warning / — / — / warning | [21](issues/21-compute-storage-vault-rules.md) | Separate platform keys from customer keys and make CMK profile-specific. |
| `virtual-machines-unattached-disks-encrypted-cmk` | C | warning / — / — / warning | [21](issues/21-compute-storage-vault-rules.md) | Verify actual disk attachment state and conditional CMK policy. |
| `sqldatabase-allow-any-ip` | C | warning / — / — / warning | [22](issues/22-sql-rules.md) | Differentiate broad ranges, the Azure-services 0.0.0.0 exception and disabled public access. |
| `sqldatabase-databases-auditing-low-retention` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Separate source and destination retention, inherited server configuration and unlimited retention. |
| `sqldatabase-databases-no-auditing` | C | warning / warning / — / warning | [22](issues/22-sql-rules.md) | Establish database vs server audit applicability and fallback. |
| `sqldatabase-databases-no-threat-detection` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Evidence from supported Defender/SQL policy; distinguish plan from per-database evidence. |
| `sqldatabase-databases-no-transparent-data-encryption` | E | warning / warning / — / warning | [22](issues/22-sql-rules.md) | Verify same database-level TDE state and excluded database types. |
| `sqldatabase-databases-threat-detection-disabled-alerts` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Map currently supported alert configuration and explicitly unsupported categories. |
| `sqldatabase-databases-threat-detection-low-retention` | C | warning / warning / — / warning | [22](issues/22-sql-rules.md) | Verify modern destination retention; historical alert retention may need retirement. |
| `sqldatabase-databases-threat-detection-send-alerts-disabled` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Compare current alert routing semantics and unavailable settings. |
| `sqldatabase-servers-auditing-low-retention` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Separate destination retention and source policy; honor unlimited retention. |
| `sqldatabase-servers-no-ad-admin-configured` | E | warning / warning / — / — | [22](issues/22-sql-rules.md) | Verify existing logical-server Entra administrator semantics; add Entra-only separately. |
| `sqldatabase-servers-no-auditing` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Check effective server policy, destinations and applicability. |
| `sqldatabase-servers-no-threat-detection` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Use modern Defender plan and resource scope where attributable. |
| `sqldatabase-servers-TDE-not-encrypted-with-customer-managed-key` | C | warning / — / — / warning | [22](issues/22-sql-rules.md) | Map protector state and reference, with CMK policy scoped explicitly. |
| `sqldatabase-servers-threat-detection-disabled-alerts` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Separate supported alerts and modern plan configuration. |
| `sqldatabase-servers-threat-detection-low-retention` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Verify availability and applicability of current alert retention. |
| `sqldatabase-servers-threat-detection-send-alerts-disabled` | C | warning / warning / — / — | [22](issues/22-sql-rules.md) | Verify alert destination and notification semantics. |
| `sqldatabase-servers-vulnerability-assessments-disabled` | C | warning / — / — / warning | [22](issues/22-sql-rules.md) | Separate classic and express VA modes, and unavailable evidence. |
| `sqldatabase-servers-vulnerability-email-notif-to-admins-owners-not-set` | C | warning / — / — / warning | [22](issues/22-sql-rules.md) | Verify notification applicability to the specific VA mode. |
| `sqldatabase-servers-vulnerability-recurring-scans-disabled` | C | warning / — / — / warning | [22](issues/22-sql-rules.md) | Differentiate implicit scheduling from explicit legacy configuration. |
| `sqldatabase-servers-vulnerability-send-scan-reports-to-not-configured` | C | warning / — / — / warning | [22](issues/22-sql-rules.md) | Verify safe supported notification evidence; defer unsupported settings. |
| `mysql-database-servers-ssl-enforcement-disabled` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Single Server API; write a separate Flexible Server transport-security requirement. |
| `postgresql-database-servers-allow-any-ip` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Single Server API; use Flexible Server firewall and private networking semantics. |
| `postgresql-database-servers-connection-throttling-not-on` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Single Server parameter; consider supported server settings independently. |
| `postgresql-database-servers-log-checkpoints-not-on` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Re-evaluate applicability and parameter availability on Flexible Server. |
| `postgresql-database-servers-log-connections-not-on` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Re-evaluate connection logging and destination evidence. |
| `postgresql-database-servers-log-disconnections-not-on` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Re-evaluate disconnection logging and destination evidence. |
| `postgresql-database-servers-log-duration-not-on` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Review supported auditing and performance/privacy tradeoffs. |
| `postgresql-database-servers-log-retention-days-less-than-4` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Use supported export and destination retention for Flexible Server. |
| `postgresql-database-servers-ssl-enforcement-disabled` | R | warning / — / — / warning | [23](issues/23-flexible-database-rules.md) | Use documented Flexible Server secure transport and TLS requirements. |
| `logging-monitoring-diagnostic-setting-does-not-exist` | C | off / — / — / off | [24](issues/24-monitor-defender-rules.md) | Determine scope/category and accepted destinations; distinguish absent optional configuration from denial. |
| `logging-monitoring-log-alert-not-exist-create-policy-assignment` | C | warning / — / — / warning | [24](issues/24-monitor-defender-rules.md) | Validate current Activity Log condition and action routing; apply profile policy. |
| `logging-monitoring-log-alert-not-exist-nsg` | C | warning/warning/warning/warning/warning / — / — / warning/warning/warning/warning/warning | [24](issues/24-monitor-defender-rules.md) | Validate scoped sensitive-change categories and action routes. |
| `logging-monitoring-log-alert-not-exist-security-solution` | C | warning/warning / — / — / warning/warning | [24](issues/24-monitor-defender-rules.md) | Validate current Defender/Activity Log event semantics and alert routes. |
| `logging-monitoring-logging-key-vault-disabled` | C | off / — / — / off | [24](issues/24-monitor-defender-rules.md) | Use resource diagnostic categories and destination status. |
| `logging-monitoring-profile-does-not-capture-all-activities` | R | warning / — / — / warning | [24](issues/24-monitor-defender-rules.md) | Legacy log profile; evaluate subscription diagnostic categories and destination coverage. |
| `securitycenter-auto-provisioning-off` | R | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Legacy MMA; plan-specific agent or agentless evidence has different meaning. |
| `securitycenter-security-contacts-email-not-set` | C | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Map current contact fields and role-based delivery. |
| `securitycenter-security-contacts-no-admin-email-notifications` | C | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Map current role/contact routing and documented notification flags. |
| `securitycenter-security-contacts-no-email-notifications` | C | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Validate current alert notification state and scope. |
| `securitycenter-security-contacts-not-set` | C | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Test absence vs the new routing provider and unavailable scope. |
| `securitycenter-security-contacts-phone-not-set` | C | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Verify current API and operational need; historical-only if unsupported or not relevant. |
| `securitycenter-settings-MCAS-integration-disabled` | R | warning / — / — / warning | [24](issues/24-monitor-defender-rules.md) | Historical integration; require documented endpoint lifecycle and replacement evidence. |
| `securitycenter-settings-WDATP-integration-disabled` | R | warning / — / — / warning | [24](issues/24-monitor-defender-rules.md) | Historical integration; distinguish modern per-plan endpoint protection evidence. |
| `securitycenter-standard-tier-not-enabled` | C | warning / warning / — / — | [24](issues/24-monitor-defender-rules.md) | Base on eligible per-resource/subscription plan/subplan, never a global legacy tier inference. |
| `appservice-authentication-disabled` | C | warning / — / — / warning | [25](issues/25-appservice-rules.md) | Assess relevant apps/slots with safe modern auth evidence and workload exceptions. |
| `appservice-client-certificates-disabled` | C | warning / — / — / warning | [25](issues/25-appservice-rules.md) | Apply where client authentication is required; distinguish modes and exclusions. |
| `appservice-ftp-deployment-enabled` | C | warning / — / — / warning | [25](issues/25-appservice-rules.md) | Separate insecure FTP from FTPS and basic publishing credentials. |
| `appservice-http-2-disabled` | C | warning / — / — / warning | [25](issues/25-appservice-rules.md) | Consider as an optional review or historical setting; establish security rationale before any default. |
| `appservice-http-allowed` | E | danger / — / — / danger | [25](issues/25-appservice-rules.md) | Verify same HTTPS-only property within matched web app scope. |
| `appservice-managed-service-identities-disabled` | C | warning / — / — / warning | [25](issues/25-appservice-rules.md) | Assess identity in context; record system- and user-assigned modes. |
| `appservice-outdated-version-dotnet` | C | warning / — / warning / warning | [25](issues/25-appservice-rules.md) | Use a dated support catalog and explicit applicability. |
| `appservice-outdated-version-java` | C | warning / — / warning / warning | [25](issues/25-appservice-rules.md) | Use a dated support catalog and explicit applicability. |
| `appservice-outdated-version-php` | C | warning / — / warning / warning | [25](issues/25-appservice-rules.md) | Use a dated support catalog and explicit applicability. |
| `appservice-outdated-version-python` | C | warning / — / warning / warning | [25](issues/25-appservice-rules.md) | Use a dated support catalog and explicit applicability. |
| `appservice-tls-v1-supported` | C | warning / — / — / warning | [25](issues/25-appservice-rules.md) | Set modern TLS policy separately; distinguish main site and SCM/slots. |
| `appservice-webapp-using-outdated-progamming-language-version` | C | off / — / — / — | [25](issues/25-appservice-rules.md) | Resolve overlap between general and language rules; keep historical spelling. |
