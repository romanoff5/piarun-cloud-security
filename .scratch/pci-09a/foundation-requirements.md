# Azure Public foundation requirements

[Programme charter](../pci-programme/spec.md) · [PCI-09A foundation](../pci-01r/issues/50-azure-foundation.md)

This is the requirements-only handoff for tickets 05–07. Give the independent writer this file, the glossary, the listed
Microsoft references, the owned Piarun contracts and independently specified fixtures. Keep reviewer-side characterization and
the inherited tree out of the writer's inputs. Verify the SDK and compatibility prerequisites before accepting the slices. Use
Azure Public for the initial isolated candidate. Supported cloud, credential deprecation, additional grants and production
default decisions stay with the owner.

## 05 — Explicit credentials

| Caller selection | Required behavior for the isolated candidate |
| --- | --- |
| CLI | Select the CLI credential explicitly and supply expected tenant context where documented. Reject conflicting modes before constructing any credential. A wrong-tenant response is a typed authentication or selection failure. |
| Device code | The compatibility route retains explicit device-code sign-in. A non-interactive request fails before prompting. The isolated path reports an explicit unsupported outcome until a cancellable device-code implementation is verified. |
| Service principal or auth input | Require explicit tenant and client IDs and the supplied credential input. The compatibility input is parsed from an explicitly provided stream. Reject missing or ambiguous identity fields before token acquisition. |
| Managed identity | Select it explicitly. Pass a caller-selected identity where the maintained credential supports it. The isolated foundation restricts it to the public VM path and refuses ambient workload or endpoint overrides. Verify named tenant/account during selection. The test transport denies metadata access. |
| Username/password | Preserve the existing compatibility route. Independent default behavior awaits the credential decision. Do not select a different credential implicitly. |

- Enforce exactly one explicit credential mode. No ambient chain, fallback, discovery or implicit token cache. Token objects remain
  inside the adapter. Keep credential choice, required input, expected scope and lifecycle distinct from individual API operations.
- Use a single approved cloud profile that binds authority, ARM and Graph endpoints and their separate token audiences. Use the
  maintained public SDK contract for ARM scopes and Graph v1.0 for any tenant data. Validate transport destinations before
  attaching a token. Reject unsupported profile names. Do not expose credentials, token values, raw SDK bodies or cursor data.
- Verify six accepted legacy selectors as compatibility inputs with expected adapter outcomes, plus absent/conflicting mode,
  invalid tenant/cloud, sign-in failure, denied Graph, cancellation and repeated selection. A wrong destination must cause zero
  token-bearing requests. Verify explicit close on success, error and cancellation.
  [Azure Identity credential chains](https://learn.microsoft.com/en-us/azure/developer/python/sdk/authentication/credential-chains) ·
  [Microsoft Graph deployments](https://learn.microsoft.com/en-us/graph/deployments)

## 06 — Tenant and subscription selection

- Accept explicit requested subscriptions or all-visible selection inside a named tenant. Two conflicting scopes produce an error
  before I/O. Preserve repeatable identities across order and duplicates. Verify subscription membership and status using the
  selected cloud and ARM operation evidence. If tenant or subscription membership is ambiguous, record a selection failure and
  retain the requested ID in safe diagnostics. Keep tenant Entra evidence separate from subscription account data.
- Report scope denial or malformed data explicitly. List completion with zero readable subscriptions is distinguishable from a
  failed list or a later failed continuation. An all-visible selection neither infers directory-wide completeness nor broadens
  access. Named management-group ancestors are a separate operation with documented permission and optional selection.
- Model examples use tenant `00000000-0000-0000-0000-000000000010`, subscription A ending in `0011` and B ending in `0012`.
  Given requested B and a readable A/B scope, report B. Given requested B with denied membership proof, report the denial scoped
  to B. Given identical subscriptions in reversed response order, preserve selection identity. A tenant-mismatch result never enters
  inventory. [Subscriptions Get](https://learn.microsoft.com/en-us/rest/api/resources/subscriptions/get?view=rest-resources-2022-12-01)

## 07 — Read operation boundary

Use the existing provider contract and run context. Record each operation's method, endpoint family and version, token
audience, allowed response fields, permission and evidence scope. Account for bounded fan-out, retry budget and cancellation before
admitting new operations. The independent layer preserves original IDs and code-level failure reason with typed collection gaps.

| Synthetic response sequence | Expected observable outcome |
| --- | --- |
| Success with an empty list and terminated pagination | Complete and empty for that operation. |
| First page has A; later page is denied | A retained, affected place incomplete, no secure result based on missing observations. |
| First page has A; continuation points to a different authority | Reject the continuation before I/O. A retained and collection marked partial. |
| Continuation repeats, payload malformed or retry limit reached | Preserve confirmed evidence. Scope a gap to the failed operation and stop the loop. |
| 429 with documented Retry-After; retry succeeds within budget | Complete only when the operation finishes. No duplicate record or runaway retry. |
| Cancellation or early stream close | No new request starts. Pending work, transports and credential handles are drained or closed. |

Use reviewed 404 rules per operation. An unread optional detail and an inapplicable detail have different outcomes. Exercise a
synthetic large collection with strict mock call counts, deterministic results and no external network. Keep the token audience
separate from response links and retain no link or credential value in results.
[Microsoft Graph paging](https://learn.microsoft.com/en-us/graph/paging) ·
[Azure Resource Manager throttling](https://learn.microsoft.com/en-us/azure/azure-resource-manager/resource-manager-request-limits)
