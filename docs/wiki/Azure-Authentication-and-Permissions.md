# Azure authentication and permissions

[Home](Home.md) | [CLI reference](CLI-Reference.md)

## Two routes

The installed `scout azure` command uses the earlier route. The independent route is opt-in, is started as a module and has other permissions.
Both were tested offline with synthetic answers only, and not against a live tenant.

| | Earlier route | Independent route |
|---|---|---|
| Start | `scout azure` | `python -m ScoutSuite.bridge.azure_cli --adapter piarun` |
| Permissions | [Below](#permission-model), not verified as a minimum | [Generated matrix](../azure/PERMISSIONS.md) and [custom role](../azure/piarun-azure-reader-role.json) |
| Rules | The historical ruleset | 28 rules, and 36 more with a [rule profile](#rule-profile) |
| Missing evidence | Not always recorded | A gap in the report for each read that failed or is not supported |

To go back, leave `--adapter piarun` out. The default names of the reports differ, so neither route replaces files of the other. With `--report-name`,
use different names yourself.

# Independent route

## Sign-in

Always name the tenant, and the subscriptions with `--subscriptions` or all visible ones with `--all-subscriptions`. Nothing is inferred, and there is
no fallback to another identity. Azure Public is the only supported cloud.

| Method | Flags | Notes |
|---|---|---|
| Azure CLI session | `--cli --tenant ID` | Microsoft Graph accepts only what the Azure CLI application has consent for. |
| Service principal | `--service-principal --tenant ID --client-id ID` | Asks for the secret at a terminal. Do not put it in the arguments. |
| Credential file | `--file-auth FILE` | JSON with exactly `tenantId`, `clientId` and `clientSecret`. Protect and delete it. |
| Managed identity of a virtual machine | `--msi --tenant ID` | `--client-id ID` selects a user-assigned identity. App Service, Functions, Arc and workload identity environments are refused. |
| Device code, user and password | Not supported | They work with the earlier route. |

```bash
az login --tenant TENANT_ID
python -m ScoutSuite.bridge.azure_cli --adapter piarun --cli --tenant TENANT_ID --subscriptions SUBSCRIPTION_ID --report-dir reports/azure
```

## Permissions

1. Put the subscription IDs in `AssignableScopes` of the [custom role](../azure/piarun-azure-reader-role.json), create it and assign it at each subscription.
   Its actions were compared with the lists of Microsoft on 2027-01-01. The built-in role Reader works too and grants more.
2. For the service `aad`, an administrator of the tenant grants `User.Read.All`, `GroupMember.Read.All` and `Application.Read.All` of Microsoft Graph.
   Without them, add `--skip aad`.
3. Only for a rule profile with `optional_reads`, grant what the [matrix](../azure/PERMISSIONS.md) lists for these reads.

```bash
az role definition create --role-definition piarun-azure-reader-role.json
az role assignment create --assignee-object-id PRINCIPAL_OBJECT_ID --assignee-principal-type ServicePrincipal --role "Piarun Azure Reader" --scope /subscriptions/SUBSCRIPTION_ID
```

An administrator runs these commands; the scanner changes nothing. Remove the assignment after the assessment. Do not grant `Directory.Read.All`, data
access to storage or vaults, or a role that can write.

## Rule profile

36 rules check what only your organization can require, such as customer-managed keys or a retention time. A JSON file turns them on:

```json
{
  "format": "piarun-azure-rule-profile",
  "format_version": 1,
  "name": "our-baseline",
  "version": "2027-01",
  "optional_reads": [],
  "settings": {
    "infrastructure": {
      "blob_storage": {"minimum_tls_version": "TLS1_2", "disallow_shared_key": true},
      "blob_recovery": {"blob_soft_delete_days": 14}
    },
    "databases": {"sql": {"require_entra_only": true}}
  }
}
```

Use it with `--rule-profile FILE`. The [example](../azure/rule-profile-example.json) has every setting, and the
[list of rules](../../.scratch/pci-09a/coverage.md#policy-dependent-rules) says which setting turns on which rule.

- An unknown name or value ends the command with 102 before anything is read.
- Name objects by their full identifier, and Azure roles by their GUID. An object that is named and not found is a gap, and the command ends with 200.
  If its subscription or service was not assessed, it is a gap too, the command only warns, and the exit code stays. So look at the missing evidence:
  a typing error in a subscription ID looks the same. With `--strict-completeness`, both give 201.
- Conditional Access and directory roles need their `optional_reads`, because each one needs a further permission. `privileged_arm_role_ids` works
  without one for active assignments; eligible ones are incomplete without `rbac.eligible_assignments`.
- `tcp_admin_ports` replaces the ports 22 and 3389 of the baseline. Repeat them if you add others.
- The report keeps the whole file. `--local` evaluates the saved evidence again by the same profile, and takes another one only with
  `--force`. To return to the baseline, give a profile with empty `settings`.

## Limits

- The [matrix](../azure/PERMISSIONS.md#what-the-route-does-not-read) lists 22 kinds of evidence that the route does not read, such as diagnostic settings and
  the configuration of web apps. Reports name them, and `--strict-completeness` gives 201 because of them.
- `--update`, `--ruleset`, `--serve`, `--host`, `--port`, `--max-rate` and `--timestamp` are refused.
- Assignments above the subscription are recorded as not verified. Management groups cannot be selected on the command line.

# Earlier route

## Authentication

| Method | Earlier route |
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

## References

- [Azure Reader](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/general#reader)
- [Azure resource provider operations](https://learn.microsoft.com/en-us/azure/role-based-access-control/resource-provider-operations)
- [Microsoft Graph permissions](https://learn.microsoft.com/en-us/graph/permissions-reference)
- [Workload identity federation](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation)
- [Current authentication source](../../ScoutSuite/providers/azure/authentication_strategy.py)
- [Current Graph facade](../../ScoutSuite/providers/azure/facade/aad.py)
