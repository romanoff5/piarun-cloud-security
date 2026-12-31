# Azure infrastructure collector evidence

PCI-09A tickets 10–13 were specified from the ticket, permission, coverage and control requirements, the independent Piarun Azure API contract and the Microsoft sources below. The writer did not inspect inherited implementation, tests, rules, templates or Git history. Fixtures are synthetic ARM wire shapes. All operations are management-plane GETs scoped to the selected subscription and, when applicable, to an admitted parent ID. Runtime projection preserves the paths and original scalar values listed in the manifests. The two Compute VHD URI leaves are represented only by presence booleans. Missing properties stay absent. This slice introduces no credentials, permissions grants, SDK dependency, output schema migration or default-route change. Rollback uses the existing compatibility route or removes the new service operations from the independent registry.

## Tags

Added on 2026-12-31. All objects of these tickets keep their ARM `tags`, except subnets, security rules, Blob services and Blob containers, which have
none. The installed Microsoft SDK models show this (network 17.1.0, compute 18.2.0, storage 17.0.0, Key Vault 8.0.0). They are older than the API
versions here, and a field that an answer does not have stays absent. The value and the name of a tag that is named like a secret, such as `password`
or `connectionString`, are left out. A secret under another name cannot be recognised. Malformed tags are a gap. This adds no request and no permission.

## Ticket 10 — Network

Every network GET pins `2025-05-01`. The subscription prefix is `/subscriptions/{subscription}/providers/Microsoft.Network`. Child prefixes are the admitted parent's ARM ID. The [Network OpenAPI contract](https://raw.githubusercontent.com/Azure/azure-rest-api-specs/main/specification/network/resource-manager/Microsoft.Network/Network/stable/2025-05-01/virtualNetwork.json) and [Watcher OpenAPI contract](https://raw.githubusercontent.com/Azure/azure-rest-api-specs/main/specification/network/resource-manager/Microsoft.Network/Network/stable/2025-05-01/networkWatcher.json) pin the schemas where the Microsoft Learn reference redirects to a newer version. [Networking RBAC actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/networking) lists the separate read actions.

| GET suffix | Read permission | Retained evidence |
| --- | --- | --- |
| [`/virtualNetworks`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/virtual-networks/list-all?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/virtualNetworks/read` | Network, subnet and peer IDs, IPv4/IPv6 ranges, and peering, DDoS and encryption settings. |
| [`{parent}/subnets`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/subnets/list?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/virtualNetworks/subnets/read` | Both prefix forms and private link policies. NSG, route, NAT, private endpoint, interface and service endpoint references. |
| [`/networkSecurityGroups`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/network-security-groups/list-all?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/networkSecurityGroups/read` | Attachments, default rule configuration and custom rule and flow log IDs. |
| [`{parent}/securityRules`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/security-rules/list?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/networkSecurityGroups/securityRules/read` | Custom rule IDs, priorities, direction, protocol, access, singular/plural address and port selectors, service tags and ASG references. |
| [`/applicationSecurityGroups`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/application-security-groups/list-all?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/applicationSecurityGroups/read` | ASG ID, name, region and provisioning state. |
| [`/networkInterfaces`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/network-interfaces/list-all?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/networkInterfaces/read` | NIC/IP configuration, forwarding, IP family and allocation. VM, private endpoint, subnet, NSG, ASG, public IP and load balancer links. |
| [`/publicIPAddresses`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/public-ip-addresses/list-all?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/publicIPAddresses/read` | Address, family, allocation, SKU, DNS name, attachment, DDoS, NAT and prefix IDs. |
| [`/privateEndpoints`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/private-endpoints/list-by-subscription?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/privateEndpoints/read` | Automatic/manual connection IDs, targets, approval state, address and attachment references. Request messages and arbitrary approval descriptions are excluded. |
| [`/routeTables`](https://learn.microsoft.com/en-us/rest/api/virtualnetwork/route-tables/list-all?view=rest-virtualnetwork-2025-05-01) | `Microsoft.Network/routeTables/read` | Route and subnet IDs, configured next hops, prefixes, and BGP overrides/propagation settings. |
| [`/networkWatchers`](https://learn.microsoft.com/en-us/rest/api/network-watcher/network-watchers/list-all?view=rest-network-watcher-2025-05-01) | `Microsoft.Network/networkWatchers/read` | Watcher ID, name, region and provisioning state. |
| [`{parent}/flowLogs`](https://learn.microsoft.com/en-us/rest/api/network-watcher/flow-logs/list?view=rest-network-watcher-2025-05-01) | `Microsoft.Network/networkWatchers/flowLogs/read` | Target and destination IDs, status, filters, format, retention and analytics settings. |

ARM route, rule, attachment and flow log data describe configuration. The collector does not run reachability probes, read effective routes/rules, call Watcher diagnostic actions or fetch log contents. A VNet/subnet/NIC target must be distinguished from an NSG target by the full target ID. Watcher existence alone proves neither VNet nor NSG logging. Existing NSG flow log resources are migration evidence and do not satisfy VNet flow log coverage. [VNet flow logs](https://learn.microsoft.com/en-us/azure/network-watcher/vnet-flow-logs-overview), [NSG flow log migration](https://learn.microsoft.com/en-us/azure/network-watcher/nsg-flow-logs-migrate).

## Ticket 11 — Compute

The subscription prefix is `/subscriptions/{subscription}/providers/Microsoft.Compute`. The extension list is scoped to the retained VM ID. [Compute RBAC actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/compute) documents the read grants.

| GET suffix | Version | Read permission | Retained evidence |
| --- | --- | --- | --- |
| [`/virtualMachines`](https://learn.microsoft.com/en-us/rest/api/compute/virtual-machines/list-all?view=rest-compute-2025-04-01) | `2025-04-01` | `Microsoft.Compute/virtualMachines/read` | VM and image IDs and marketplace descriptors, VM size, NIC links, disk controller and attachments. CMK references, ADE state and vault references, host encryption, security type, Secure Boot and vTPM. VHD URI presence is boolean only. |
| [`/disks`](https://learn.microsoft.com/en-us/rest/api/compute/disks/list?view=rest-compute-2025-01-02) | `2025-01-02` | `Microsoft.Compute/disks/read` | Attachment IDs and state, source relationships, disk generation, image security capability, SSE, ADE, disk access, CMK and security SKU metadata. |
| [`/images`](https://learn.microsoft.com/en-us/rest/api/compute/images/list?view=rest-compute-2025-04-01) | `2025-04-01` | `Microsoft.Compute/images/read` | Image generation, VM and disk/snapshot sources, OS state, encryption set and SKU links. |
| [`/snapshots`](https://learn.microsoft.com/en-us/rest/api/compute/snapshots/list?view=rest-compute-2025-04-01) | `2025-01-02` | `Microsoft.Compute/snapshots/read` | Source, generation, security capability, SSE, ADE, CMK references, snapshot access/state and incremental status. |
| [`{parent}/extensions`](https://learn.microsoft.com/en-us/rest/api/compute/virtual-machine-extensions/list?view=rest-compute-2025-04-01) | `2025-04-01` | `Microsoft.Compute/virtualMachines/extensions/read` | Full extension ID, publisher, type, handler version, provisioning state and upgrade flags. |

VM OS/custom/user data, extension public and protected settings, instance-view messages, VHD or import URLs, secret/key URLs and disk contents are excluded. Raw VHD links and extension inputs may contain credentials. Restricting the projection to approved leaves and boolean VHD presence keeps those values out of the report. A VM NIC reference is available for a later join even with Network deselected. SSE configuration, ADE state and guest/host encryption are separate evidence. Retained OS disk generation and `supportedCapabilities.supportedSecurityOption` supply observed image/disk compatibility. Trusted Launch eligibility also depends on the VM size and image restrictions. Missing marketplace or gallery metadata can leave eligibility unresolved. [Trusted Launch compatibility](https://learn.microsoft.com/en-us/azure/virtual-machines/trusted-launch), [managed disk encryption modes](https://learn.microsoft.com/en-us/azure/virtual-machines/disk-encryption-overview).

## Ticket 12 — Storage

Every Storage GET pins `2025-06-01`. The subscription prefix is `/subscriptions/{subscription}/providers/Microsoft.Storage`. [Storage RBAC actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/storage) documents the read grants.

| GET suffix | Read permission | Retained evidence |
| --- | --- | --- |
| [`/storageAccounts`](https://learn.microsoft.com/en-us/rest/api/storagerp/storage-accounts/list?view=rest-storagerp-2025-06-01) | `Microsoft.Storage/storageAccounts/read` | Account type/location, HTTPS/TLS, anonymous/shared-key defaults, account network ACL/default/bypass/private links, encryption sources/service types, CMK identifiers and rotation timestamp, key creation timestamps/expiry policy and account immutability default. |
| [`{parent}/blobServices/default`](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-services/get-service-properties?view=rest-storagerp-2025-06-01) | `Microsoft.Storage/storageAccounts/blobServices/read` | Default Blob service ID and blob/container delete retention, versioning, change feed and restore policy. |
| [`{parent}/blobServices/default/containers`](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-containers/list?view=rest-storagerp-2025-06-01) | `Microsoft.Storage/storageAccounts/blobServices/containers/read` | Container ID and public access setting, encryption scope, immutability and legal hold flags, lease and last-modified metadata. |

Anonymous access depends on both the account allowance and container setting. An unavailable second page leaves access posture incomplete. Account `keyCreationTime` timestamps are approved key-age evidence when returned. Missing timestamps are unknown, and the collector neither verifies key use nor attempts rotation or Lists Keys. It does not retrieve SAS, account keys, container metadata values or Blob contents. Blob child reads for unsupported account kinds can produce an explicit unavailable result. The SDK wire responses are consumed only through ARM. [Azure Storage account key rotation](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-keys-manage).

## Ticket 13 — Key Vault

All Key Vault GETs use `2024-11-01`. The subscription prefix is `/subscriptions/{subscription}/providers/Microsoft.KeyVault`. Azure Monitor diagnostic settings are an explicit capability gap. Microsoft's REST contract exposes the applicable GET at `2021-05-01-preview`, and the template history documents preview versions. [Key Vault RBAC actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/security), [Monitor diagnostic settings list](https://learn.microsoft.com/en-us/rest/api/monitor/diagnostic-settings/list?view=rest-monitor-2021-05-01-preview), [diagnostic settings API history](https://learn.microsoft.com/en-us/azure/templates/microsoft.insights/change-log/diagnosticsettings).

| GET suffix | Read permission | Retained evidence |
| --- | --- | --- |
| [`/vaults`](https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription?view=rest-keyvault-keyvault-2024-11-01) | `Microsoft.KeyVault/vaults/read` | Vault ID, region, tenant, SKU, RBAC mode, legacy policy principal IDs and action names, recovery and deployment flags, public access, ACLs and private endpoint references. |
| [`{parent}/privateEndpointConnections`](https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/private-endpoint-connections/list-by-resource?view=rest-keyvault-keyvault-2024-11-01) | `Microsoft.KeyVault/vaults/privateEndpointConnections/read` | Connection ID, endpoint ID, provisioning and approval state, and action status. |

Policy action names under keys, secrets and certificates are permissions metadata. No secret/key/certificate values, vault endpoint calls, private endpoint probes or diagnostic payloads are read. Management transport is HTTPS to the ARM destination. The collector does not measure data endpoint transport. Older responses can omit flags, and an unavailable connection page supplies no evidence that private connectivity is absent.
