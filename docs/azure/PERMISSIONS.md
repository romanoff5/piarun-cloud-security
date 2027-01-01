# Permissions of the independent Azure route

Written by `tools/azure_permissions.py` from the declared reads of the collectors. Do not edit it by hand.
How to grant the permissions is in the [guide](../wiki/Azure-Authentication-and-Permissions.md). The installed `scout azure`
command uses the earlier route, which needs others. The names of the actions and Graph permissions were compared with the
documentation of Microsoft on 2027-01-01. No request was made to a live tenant.

Every request is a `GET`. The route reads no secret, key, connection string or application setting, and no content of a
storage account or database.

## Azure Resource Manager

The [custom role](piarun-azure-reader-role.json) has exactly these actions.

| Read | Permission | API version |
| --- | --- | --- |
| `list_subscriptions` | `Microsoft.Resources/subscriptions/read` | 2022-12-01 |
| `get_subscription` | `Microsoft.Resources/subscriptions/read` | 2022-12-01 |
| `appservice.site_private_endpoints` | `Microsoft.Web/sites/privateEndpointConnections/read` | 2024-11-01 |
| `appservice.site_publishing_policies` | `Microsoft.Web/sites/basicPublishingCredentialsPolicies/read` | 2024-11-01 |
| `appservice.sites` | `Microsoft.Web/sites/read` | 2024-11-01 |
| `appservice.slot_publishing_policies` | `Microsoft.Web/sites/slots/basicPublishingCredentialsPolicies/read` | 2024-11-01 |
| `appservice.slots` | `Microsoft.Web/sites/slots/read` | 2024-11-01 |
| `keyvault.private_endpoint_connections` | `Microsoft.KeyVault/vaults/privateEndpointConnections/read` | 2024-11-01 |
| `keyvault.vaults` | `Microsoft.KeyVault/vaults/read` | 2024-11-01 |
| `loggingmonitoring.activity_log_alerts` | `Microsoft.Insights/activityLogAlerts/read` | 2020-10-01 |
| `loggingmonitoring.log_profiles` | `Microsoft.Insights/logProfiles/read` | 2016-03-01 |
| `mysqldatabase.firewall_rules` | `Microsoft.DBforMySQL/flexibleServers/firewallRules/read` | 2024-12-30 |
| `mysqldatabase.parameter_audit_log_enabled` | `Microsoft.DBforMySQL/flexibleServers/configurations/read` | 2024-12-30 |
| `mysqldatabase.parameter_audit_log_events` | `Microsoft.DBforMySQL/flexibleServers/configurations/read` | 2024-12-30 |
| `mysqldatabase.parameter_require_secure_transport` | `Microsoft.DBforMySQL/flexibleServers/configurations/read` | 2024-12-30 |
| `mysqldatabase.parameter_tls_version` | `Microsoft.DBforMySQL/flexibleServers/configurations/read` | 2024-12-30 |
| `mysqldatabase.servers` | `Microsoft.DBforMySQL/flexibleServers/read` | 2024-12-30 |
| `network.application_security_groups` | `Microsoft.Network/applicationSecurityGroups/read` | 2025-05-01 |
| `network.flow_logs` | `Microsoft.Network/networkWatchers/flowLogs/read` | 2025-05-01 |
| `network.network_interfaces` | `Microsoft.Network/networkInterfaces/read` | 2025-05-01 |
| `network.network_security_groups` | `Microsoft.Network/networkSecurityGroups/read` | 2025-05-01 |
| `network.network_watchers` | `Microsoft.Network/networkWatchers/read` | 2025-05-01 |
| `network.private_endpoints` | `Microsoft.Network/privateEndpoints/read` | 2025-05-01 |
| `network.public_ip_addresses` | `Microsoft.Network/publicIPAddresses/read` | 2025-05-01 |
| `network.route_tables` | `Microsoft.Network/routeTables/read` | 2025-05-01 |
| `network.security_rules` | `Microsoft.Network/networkSecurityGroups/securityRules/read` | 2025-05-01 |
| `network.subnets` | `Microsoft.Network/virtualNetworks/subnets/read` | 2025-05-01 |
| `network.virtual_networks` | `Microsoft.Network/virtualNetworks/read` | 2025-05-01 |
| `postgresqldatabase.firewall_rules` | `Microsoft.DBforPostgreSQL/flexibleServers/firewallRules/read` | 2024-08-01 |
| `postgresqldatabase.parameter_log_connections` | `Microsoft.DBforPostgreSQL/flexibleServers/configurations/read` | 2024-08-01 |
| `postgresqldatabase.parameter_log_disconnections` | `Microsoft.DBforPostgreSQL/flexibleServers/configurations/read` | 2024-08-01 |
| `postgresqldatabase.parameter_pgaudit_log` | `Microsoft.DBforPostgreSQL/flexibleServers/configurations/read` | 2024-08-01 |
| `postgresqldatabase.parameter_require_secure_transport` | `Microsoft.DBforPostgreSQL/flexibleServers/configurations/read` | 2024-08-01 |
| `postgresqldatabase.parameter_ssl_max_protocol_version` | `Microsoft.DBforPostgreSQL/flexibleServers/configurations/read` | 2024-08-01 |
| `postgresqldatabase.parameter_ssl_min_protocol_version` | `Microsoft.DBforPostgreSQL/flexibleServers/configurations/read` | 2024-08-01 |
| `postgresqldatabase.servers` | `Microsoft.DBforPostgreSQL/flexibleServers/read` | 2024-08-01 |
| `rbac.assignments` | `Microsoft.Authorization/roleAssignments/read` | 2022-04-01 |
| `rbac.definitions` | `Microsoft.Authorization/roleDefinitions/read` | 2022-04-01 |
| `securitycenter.assessments` | `Microsoft.Security/assessments/read` | 2021-06-01 |
| `securitycenter.pricings` | `Microsoft.Security/pricings/read` | 2024-01-01 |
| `sqldatabase.database_auditing` | `Microsoft.Sql/servers/databases/auditingSettings/read` | 2023-08-01 |
| `sqldatabase.database_express_assessment` | `Microsoft.Sql/servers/databases/sqlVulnerabilityAssessments/read` | 2023-08-01 |
| `sqldatabase.database_threat_protection` | `Microsoft.Sql/servers/databases/advancedThreatProtectionSettings/read` | 2023-08-01 |
| `sqldatabase.databases` | `Microsoft.Sql/servers/databases/read` | 2023-08-01 |
| `sqldatabase.entra_administrators` | `Microsoft.Sql/servers/administrators/read` | 2023-08-01 |
| `sqldatabase.entra_only` | `Microsoft.Sql/servers/azureADOnlyAuthentications/read` | 2023-08-01 |
| `sqldatabase.firewall_rules` | `Microsoft.Sql/servers/firewallRules/read` | 2023-08-01 |
| `sqldatabase.server_auditing` | `Microsoft.Sql/servers/auditingSettings/read` | 2023-08-01 |
| `sqldatabase.server_encryption_protector` | `Microsoft.Sql/servers/encryptionProtector/read` | 2023-08-01 |
| `sqldatabase.server_express_assessment` | `Microsoft.Sql/servers/sqlVulnerabilityAssessments/read` | 2023-08-01 |
| `sqldatabase.server_threat_protection` | `Microsoft.Sql/servers/advancedThreatProtectionSettings/read` | 2023-08-01 |
| `sqldatabase.servers` | `Microsoft.Sql/servers/read` | 2023-08-01 |
| `sqldatabase.transparent_data_encryption` | `Microsoft.Sql/servers/databases/transparentDataEncryption/read` | 2023-08-01 |
| `storageaccounts.accounts` | `Microsoft.Storage/storageAccounts/read` | 2025-06-01 |
| `storageaccounts.blob_containers` | `Microsoft.Storage/storageAccounts/blobServices/containers/read` | 2025-06-01 |
| `storageaccounts.blob_services` | `Microsoft.Storage/storageAccounts/blobServices/read` | 2025-06-01 |
| `virtualmachines.disks` | `Microsoft.Compute/disks/read` | 2025-01-02 |
| `virtualmachines.extensions` | `Microsoft.Compute/virtualMachines/extensions/read` | 2025-04-01 |
| `virtualmachines.images` | `Microsoft.Compute/images/read` | 2025-04-01 |
| `virtualmachines.snapshots` | `Microsoft.Compute/snapshots/read` | 2025-01-02 |
| `virtualmachines.virtual_machines` | `Microsoft.Compute/virtualMachines/read` | 2025-04-01 |

## Azure Resource Manager, only with a rule profile

Not in the role. Add an action if the profile lists its read in `optional_reads`.

| Read | Permission | API version |
| --- | --- | --- |
| `rbac.deny_assignments` | `Microsoft.Authorization/denyAssignments/read` | 2022-04-01 |
| `rbac.eligible_assignments` | `Microsoft.Authorization/roleEligibilityScheduleInstances/read` | 2020-10-01 |

## Microsoft Graph

For the service `aad`. These are granted to an application and not by an Azure role.

| Read | Permission | API version |
| --- | --- | --- |
| `aad.applications` | `Application.Read.All` | v1.0 |
| `aad.group_members` | `GroupMember.Read.All` | v1.0 |
| `aad.groups` | `GroupMember.Read.All` | v1.0 |
| `aad.service_principals` | `Application.Read.All` | v1.0 |
| `aad.users` | `User.Read.All` | v1.0 |

## Microsoft Graph, only with a rule profile

| Read | Permission | API version |
| --- | --- | --- |
| `aad.authorization_policy` | `Policy.Read.All` | v1.0 |
| `aad.conditional_access` | `Policy.Read.All` | v1.0 |
| `aad.role_assignments` | `RoleManagement.Read.Directory` | v1.0 |
| `aad.role_definitions` | `RoleManagement.Read.Directory` | v1.0 |

## What the route does not read

No permission closes these gaps. A report lists those of its services.

| Evidence | Reason |
| --- | --- |
| `aad.applications` | `graph_application_credential_expiry_unavailable` |
| `aad.group_members` | `graph_hidden_members_visibility_unverified` |
| `aad.group_members` | `graph_v1_group_service_principals_unavailable` |
| `aad.role_eligibility` | `graph_pim_eligibility_unverified` |
| `aad.service_principals` | `graph_principal_credential_expiry_unavailable` |
| `appservice.auth_settings` | `least_privilege_unverified` |
| `appservice.site_config` | `secret_bearing_response` |
| `appservice.slot_config` | `secret_bearing_response` |
| `appservice.slot_private_endpoints` | `least_privilege_unverified` |
| `keyvault.diagnostic_settings` | `azure_monitor_diagnostic_settings_preview_only` |
| `loggingmonitoring.action_group_recipients` | `secret_bearing_response` |
| `loggingmonitoring.diagnostic_categories` | `stable_api_unavailable` |
| `loggingmonitoring.resource_diagnostic_settings` | `stable_api_unavailable` |
| `loggingmonitoring.subscription_diagnostic_settings` | `stable_api_unavailable` |
| `mysqldatabase.diagnostic_settings` | `stable_api_unavailable` |
| `postgresqldatabase.diagnostic_settings` | `stable_api_unavailable` |
| `rbac.assignment_schedules` | `rbac_assignment_schedules_unavailable` |
| `securitycenter.notification_contacts` | `stable_api_unavailable` |
| `securitycenter.resource_plan_coverage` | `scope_not_collected` |
| `sqldatabase.audit_diagnostic_destinations` | `stable_api_unavailable` |
| `sqldatabase.classic_assessment` | `secret_bearing_response` |
| `sqldatabase.legacy_security_alert_policy` | `secret_bearing_response` |
