# Azure authentication and permissions

[Home](Home.md) | [CLI reference](CLI-Reference.md)

## Implementation status

The current main CLI uses the compatibility adapter. The independent PCI-09A adapter is subject to integration and artifact acceptance. Its isolated branch was not available for this documentation review; do not assume its credential or permission contract is identical.

## Authentication

| Method | Current main |
|---|---|
| Azure CLI interactive/federated login | --cli; AzureCliCredential |
| Device code | --user-account-browser --tenant ID; DeviceCodeCredential |
| Managed identity | --msi; ManagedIdentityCredential |
| Service principal with client secret | --service-principal --tenant ID --client-id ID; secret prompted interactively |
| Credential JSON | --file-auth FILE; tenantId, clientId, clientSecret |
| Username/password | Legacy; avoid, incompatible with many MFA policies |
| Direct workload identity, certificate or federated token | Not exposed by current scanner parser; do not assume support |

### Interactive assessor and external tenant

Use a dedicated Entra identity or approved B2B guest with access to the target tenant. Complete MFA and Conditional Access requirements.

```bash
az login --tenant TENANT_ID
az account set --subscription SUBSCRIPTION_ID
az account show --query "{tenant:tenantId,subscription:id,user:user.name}"
scout azure --cli --subscriptions SUBSCRIPTION_ID --report-dir reports/azure --report-name azure-audit --strict-completeness
```

Replace placeholders with approved identifiers. The compatibility adapter enumerates accessible subscriptions and may infer the first accessible subscription and tenant if unspecified. Always specify subscriptions; verify the intended tenant and identity independently. The parser does not accept --tenant with --cli or --msi. Do not use --all-subscriptions unless every accessible subscription is authorised.

Device code alternative: scout azure --user-account-browser --tenant TENANT_ID --subscriptions SUBSCRIPTION_ID. Enter the code only at the official Microsoft sign-in page for your own initiated session.

### Managed identity

Run on an approved Azure workload with an assigned managed identity. Grant only the assessment scope. Current CLI does not expose a user-assigned identity selector; verify which identity is actually used.

```bash
scout azure --msi --subscriptions SUBSCRIPTION_ID --no-browser --strict-completeness
```

### Service principal

Use a dedicated application/service principal in the target tenant. The interactive CLI can prompt for the secret without putting it in arguments:

```bash
scout azure --service-principal --tenant TENANT_ID --client-id CLIENT_ID --subscriptions SUBSCRIPTION_ID
```

Avoid --client-secret in shell arguments. The file-auth route stores a client secret and requires protected storage and disposal. Do not commit credentials.

### Federated workload identity

OIDC federation can eliminate stored client secrets in CI. Configure an Entra federated identity credential restricted to the approved issuer, subject and audience, and grant the resulting service principal the assessment permissions. A supported Azure CLI login using the CI platform's official federation integration may then be consumed by --cli. This composition is not independently live-verified. Do not assume the scanner directly consumes AZURE_FEDERATED_TOKEN_FILE, DefaultAzureCredential or certificate credentials: the current adapter does not instantiate those credential types. Do not print tokens or weaken Conditional Access.

## Permission model

ARM management-plane RBAC and Microsoft Graph directory permissions are separate. Assign only approved subscription scopes and directory access; neither grants the other.

| Evidence | Candidate permission baseline |
|---|---|
| Subscription/resource inventory, network, compute, storage configuration, SQL, App Service, Key Vault configuration, monitoring and security posture | Azure Reader at each approved subscription; review actual operation requirements |
| ARM role assignments and definitions | Microsoft.Authorization/roleAssignments/read and roleDefinitions/read |
| Graph guest users and user lookup | User.Read.All |
| Graph groups | Group.Read.All |
| Graph applications and service principals | Application.Read.All |
| Graph authorizationPolicy | Policy.Read.All |

The Graph rows are candidate read permissions for observed compatibility endpoints, not a certified minimum. Check delegated versus application permissions, required properties, admin consent and endpoint-specific restrictions against Microsoft documentation. A delegated Azure CLI token does not automatically gain arbitrary Graph scopes from a separate app registration. Do not grant Directory.Read.All, Global Administrator or broad write roles merely to make a scan succeed. Reader is a practical starting baseline, not a verified exact custom role. Some reads may require additional actions; record gaps rather than granting blanket access.

### Administrator provisioning example

An authorised administrator can assign Reader to the dedicated service principal or managed identity using its object ID (not application/client ID):

```bash
az role assignment create --assignee-object-id PRINCIPAL_OBJECT_ID --assignee-principal-type ServicePrincipal --role Reader --scope /subscriptions/SUBSCRIPTION_ID
```

This is an administrative change, not a scanner command. Repeat only for approved subscriptions. For Graph application permissions, configure the required Microsoft Graph application permissions on the appropriate identity and obtain authorised tenant admin consent; managed identities require the corresponding app-role assignments. Delegated permissions need the correct client and consent. Review and remove temporary assignments after the engagement.

## Data boundary and validation

Do not grant storage data-plane access, Key Vault secret/key retrieval, SQL data access, credential listing or write permissions as a default. Compatibility collectors have not been comprehensively audited for all operation requirements here. Some Graph calls use beta endpoints; paging and completeness limitations must be considered. Review denied calls and evidence, not just exit status. AWS --preflight is not an Azure feature.

Before publishing an exact custom role for PCI-09A, reconcile its actual ARM operations, Graph endpoints and declared gaps against official action references, validate permission types and negative tests, and pin the manifest to the integrated version. No deployable custom role is claimed by this guide.

## References

- [Azure Reader](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/general#reader)
- [Azure resource provider operations](https://learn.microsoft.com/en-us/azure/role-based-access-control/resource-provider-operations)
- [Microsoft Graph permissions](https://learn.microsoft.com/en-us/graph/permissions-reference)
- [Workload identity federation](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation)
- [Current authentication source](../../ScoutSuite/providers/azure/authentication_strategy.py)
- [Current Graph facade](../../ScoutSuite/providers/azure/facade/aad.py)
