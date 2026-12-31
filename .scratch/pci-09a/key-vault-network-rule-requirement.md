# Requirement for the rule writer: Key Vault public network access

[Programme charter](../pci-programme/spec.md) · [Writer requirements](rule-writer-requirements.md) ·
[Ticket 21](issues/21-compute-storage-vault-rules.md) · [Requirement for the other two Key Vault rules](key-vault-rule-requirement.md)

Date: 2026-12-31. Status: **approved by the owner on 2026-12-31 and implemented in `69b5c4e25`.** The reviewing session wrote it for `.scratch/pci-09a/`, where
the links work.

The change concerns `azure.key-vault.broad-public-network-access` in `piarun/rules/azure/vault.py` and its tests. No other rule, no collector, no rule
ID and no level changes.

## Triage

After "Stabilisation and delivery discipline" in the programme charter (`08b9f66e2`):

| Question | Answer |
| --- | --- |
| Impact | A vault that is open to all networks by default is unknown and not flagged. The finding is incomplete. There is **no false secure result**. |
| Scope | One rule, one kind. Vaults for which Azure does not report both settings, or reports one with another spelling |
| Origin | Newly identified requirement. The rule is independent code and follows its present requirement. |
| Optional? | No. Public access of vaults is required coverage (NS-2, DP-8) in the [control requirements](control-requirements.md). |
| Blocks ticket 21 or 27? | Not by the criteria of the charter, because nothing is called secure without evidence. The owner decides. |

**Disposition:** part of ticket 21, with one writer session and one review of this rule only. Until it is implemented, such vaults are only visible as
unknown. Offline work on `ticket-50` only: no push, integration or live check follows from this approval.

## Decisions of the owner

Both were approved on 2026-12-31 with this requirement.

1. **Documented defaults.** The [writer requirements](rule-writer-requirements.md) do not let the default catalogue infer reachability from missing
   fields. This rule gets an exception, as the other two Key Vault rules did. It concerns the configuration of the vault only. The finding must not
   say that somebody can reach the vault or read from it.
2. **`SecuredByPerimeter`** is secure, because without a perimeter all public traffic is denied, and with one only its rules admit traffic.
   The collector does not read the rules of the perimeter.

## Facts

Read on 2026-12-31 in Microsoft's documentation, not checked against a live tenant:

| Subject | Fact | Source |
| --- | --- | --- |
| `publicNetworkAccess` | The default is enabled. If it is disabled, the firewall rules do not count, and only private endpoints and trusted Microsoft services get in. It is a plain string: the description has the values in lower case, the examples have `Enabled`. | [List By Subscription](https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription?view=rest-keyvault-keyvault-2024-11-01), [Create Or Update](https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/create-or-update?view=rest-keyvault-keyvault-2024-11-01) |
| `networkAcls` | The firewall of a new vault is off, and then all applications can send requests to it. Sign-in and permissions still apply. | [Network security](https://learn.microsoft.com/en-us/azure/key-vault/general/network-security) |
| `networkAcls.defaultAction` | `Allow` or `Deny`, used when no rule matches. No default is documented for it. | List By Subscription |
| `networkAcls.bypass` | `AzureServices` if it is not specified | List By Subscription |
| Both together | Microsoft's own policy reports a vault unless the default action is `Deny` or public access is `Disabled`. A vault without a value is reported too. | [Built-in policy, version 3.3.0](https://github.com/Azure/azure-policy/blob/master/built-in-policies/policyDefinitions/Key%20Vault/FirewallEnabled_Audit.json) |
| `SecuredByPerimeter` | Public traffic is denied without a perimeter. With one, its rules decide. | [Transition to a perimeter](https://learn.microsoft.com/en-us/azure/private-link/network-security-perimeter-transition) |

**Inference:** no page says that a missing `networkAcls` means "allow all". It follows from the default firewall and from Microsoft's policy.

## Outcomes

Upper and lower case do not matter for the three values of `publicNetworkAccess` and the two of `defaultAction`.

- **Not reported:** missing or `null`. If `networkAcls` is missing or `null`, its default action is not reported either.
- **Unusable:** another text or type, a `networkAcls` that is no object, or a value that the collector left out as malformed.

The first line that fits decides about a vault that was read:

| `publicNetworkAccess` | Default action | Outcome |
| --- | --- | --- |
| `Disabled` | Any | Secure |
| `SecuredByPerimeter` | Any | Secure (decision 2) |
| Unusable | Any | Unknown |
| `Enabled` or not reported | `Deny` | Secure |
| `Enabled` or not reported | `Allow` or not reported | **Insecure** |
| `Enabled` or not reported | Unusable | Unknown |

- "Malformed" works as in the [other requirement](key-vault-rule-requirement.md#missing-or-malformed): a setting that is absent while its own subscription has
  the gap `malformed_response_field` for `keyvault.vaults` is unusable. `null` is still "not reported". The same limit applies.
- A vault without readable `properties` is unknown. A vault that could not be read has no item, and its gap makes the finding incomplete.
- No item that the present rule calls secure or insecure gets another outcome.

## Evidence and text

- The names `publicNetworkAccess`, `defaultNetworkAction` and `networkBypass` stay. A text that Azure reported stays as Azure wrote it, also if the
  rule does not know it.
- `settingsNotReported` and `settingsNotUsable` name the settings without a usable value, as in the other two rules. The evidence does not show a
  default as if Azure had reported it.
- The bypass decides nothing. Trusted Microsoft services get in also when public access is disabled.
- Reason and remediation also fit a vault for which Azure reported neither setting. They do not claim that the vault was reached.

## Tests

Answers in the form of ARM through the real collector, only in the test files of the Key Vault rules:

- Every line of the table, with each form of "not reported" and "unusable", and both spellings
- The sample answer of Microsoft's list page, which has neither setting: insecure
- A malformed value of this vault, of another vault and of another subscription
- A denied read, a vault without readable `properties`, and vaults on two pages
- The evidence of each kind of value, also after a saved report was read again, and a hostile text as `publicNetworkAccess` on the page

The full suite does not run on the owner's computer. An own check for the reviewer is in the shared notes, not for the writer.

## Not in this change

- **Wide IP rules.** `Deny` with an IP rule for all addresses is secure here, because the rule asks for the default only. Whether Azure accepts such a
  rule is not documented. It is a candidate for the backlog.
- **Perimeters in enforced mode** override the setting of the vault. The collector does not read them, so a vault flagged for `Allow` can be protected.
- **The earlier rule** `keyvault-public-traffic-allowed` gets no alias. Its exceptions are not carried over.
- **Saved reports:** `--local` uses the present rules, so an older report can show newly flagged vaults. That is intended.

## Check

The reviewing session accepted the change on 2026-12-31, without a finding above low. It compared 210 combinations of values with the table, live and replayed,
and 182 combinations for the other two Key Vault rules, without a difference. It removed 19 safeguards one at a time in copies, and a test failed for each.
319 tests and 564 subtests passed, and the quick gates. Live Azure, the full suite and a review by a person are open.

## Rollback

Revert the commit of the change. No format, ID or stored exception changes.
