# Azure Public foundation operation receipt

[Programme charter](../pci-programme/spec.md) · [SDK evidence](foundation-environment.md) · [Foundation contract](foundation-requirements.md) ·
[Code manifest](../../piarun/providers/azure/manifest.py)

No Piarun CLI, compatibility adapter, shared dependency or package entry point invokes this foundation. The Azure-owned
interfaces expose `CredentialOptions`, `AzureCredential`, `SubscriptionScope`, `AzureOperations`,
`select_subscriptions`, `AzureHttpTransport` and an off-by-default provider contract for a verified subscription. A selected
service with no implementation yields an unsupported collection gap. No Azure service collector is part of this receipt.

| Enabled operation | Method, host and version | Audience and permission | Observed data and scope |
| --- | --- | --- | --- |
| List Subscriptions | GET `management.azure.com/subscriptions`, ARM `2022-12-01` | `https://management.azure.com/.default`, `Microsoft.Resources/subscriptions/read` within visible scope | Caller tenant, only with tenant-bound credentials. List envelope, opaque continuation and subscription fields below. Empty complete list is distinct from a denial. |
| Get Subscription | GET `management.azure.com/subscriptions/{subscriptionId}`, ARM `2022-12-01` | Same ARM audience and read permission at named subscription | Explicit requested account. Match subscription and returned tenant identifiers. Preserve distinct disabled, absent, denied and mismatched observations. |

[ARM Subscriptions Get](https://learn.microsoft.com/en-us/rest/api/resources/subscriptions/get?view=rest-resources-2022-12-01) ·
[ARM Reader actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/general#reader)

The allowlist retains original subscription resource ID, subscription and tenant IDs, name, state, authorization source,
managed-by tenant IDs, placement/quota/spending policy descriptors and subscription tags. SDK models and returned additional
configuration are never serialized wholesale. Transport and diagnostic objects avoid exposing tokens, auth input, raw bodies,
cursor text and headers. A returned list observation cannot establish an unknown tenant's completeness. The isolated managed
identity mode uses named reads only. Inventory positions and gaps use the existing typed Piarun model.

## Transport and completeness

- Read-only foundation methods admit exact HTTPS ARM origin and subscription paths, with no arbitrary URI, redirects, cookies,
  environment proxy or disabled TLS verification. The concrete transport requests identity encoding and rejects unexpected
  encodings without reading the body. Non-success bodies are discarded. The transport uses public aiohttp middleware to stop
  its implicit connection replay, keeping retry counts under the operation budget. HTTPS requests and SDK auth are mocked in all tests.
- Subscription continuations require the same host, path and stable API version, with exactly one opaque `$skiptoken`. Repeated
  or rejected continuation becomes partial if an earlier page succeeded. The pinned evidence covers this supported synthetic
  shape. The validated request is passed to aiohttp already encoded so that cursor escape sequences retain their original
  representation. A different continuation format becomes a gap until it can be verified. Azure cloud behavior remains untested.
- Default limits are eight concurrent operations, 60 seconds per attempt, four attempts per page, 12 retries per operation,
  30 seconds maximum retry delay, 4,096 pages, 8 MiB per body and 128 MiB cumulative response evidence per read. Limits bound
  pauses and retained evidence for Azure Public subscription selection. Hitting one produces a scoped gap with confirmed
  records retained. Valid empty inventory is distinguishable from denied, malformed, unsupported and partial evidence.
- The run-local manager attaches to an existing Azure `RunContext` when present. Cancellation and early close drain in-flight
  work first and close owned HTTP and credential handles. Handle provenance is independent of the legacy route.

Graph uses a distinct Azure Public audience. Tenant Graph collection and ARM management-group traversal have no enabled
method in this foundation. Additional Azure clouds, managed-identity host variants, a cancellable device-code route,
password retirement and service-specific permission additions remain outside this acceptance boundary.
