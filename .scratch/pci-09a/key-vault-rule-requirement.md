# Requirement for the rule writer: Key Vault protection and access model

[Programme charter](../pci-programme/spec.md) · [Writer requirements](rule-writer-requirements.md) · [Ticket 21](issues/21-compute-storage-vault-rules.md)

Date: 2026-12-31. Status: approved by the owner, not assigned yet.

An independent writer changes `piarun/rules/azure/vault.py` and its tests, under the [writer requirements](rule-writer-requirements.md). The writer opens
only what they allow. No other rule, no collector and no rule ID changes.

## Facts

Read on 2026-12-31 in Microsoft's documentation, not checked against a live tenant:

| Subject | Fact | Source |
| --- | --- | --- |
| `enablePurgeProtection` | It is off unless somebody turns it on, and it cannot be turned off again. The API does not accept `false`. So a vault without the protection has no value. | [Vaults, List By Subscription](https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription?view=rest-keyvault-keyvault-2024-11-01), [soft delete](https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview) |
| `enableSoftDelete` | It is on by default for new vaults and cannot be turned off again. Vaults without it can still exist. Purge protection works only together with it. | The same pages |
| `enableRbacAuthorization` | A vault where it is `null` uses access policies, as with `false`. | [Default access model](https://learn.microsoft.com/en-us/azure/key-vault/general/access-control-default) |

## `azure.key-vault.purge-protection-disabled`

The first line that fits decides about a vault that was read:

| `enableSoftDelete` | `enablePurgeProtection` | Outcome |
| --- | --- | --- |
| `false` | Any | **Insecure**, because purge protection has no effect without soft delete |
| Any | Missing, `null` or `false` | **Insecure** (today, missing and `null` are unknown) |
| Any | Another type, or a value that the collector left out as malformed | Unknown |
| Another type, or left out as malformed | `true` | Unknown |
| `true`, missing or `null` | `true` | Secure |

- A vault that could not be read has no item, and its gap makes the finding incomplete, as today.
- The evidence has both settings. For a missing one it says that Azure reported no value. It does not say `false`.
- Reason and remediation also fit a vault without soft delete.
- Tests use answers in the form of ARM through the real collector, also for the malformed value. Without them, a dropped value would look like a missing one.

**Risk today:** probably most vaults without the protection are unknown and not flagged. Somebody with the right to purge can delete such a vault and its
keys for good before the retention period ends.

## `azure.key-vault.legacy-authorization-mode`

| `enableRbacAuthorization` of a vault that was read | Outcome |
| --- | --- |
| `true` | Secure |
| Missing, `null` or `false` | **Insecure** (today, missing and `null` are unknown) |
| Another type, or a value that the collector left out as malformed | Unknown |

The level stays "review". The points above about evidence, unread vaults and tests apply here too.

## Missing or malformed

The collector leaves out an object or a list with objects, and records the gap `malformed_response_field` for the read and the subscription. It names neither
the vault nor the field. So a rule cannot tell which vault had the malformed value (found by the writer, reproduced on 2026-12-31).

- A setting that is absent while its own subscription has this gap for `keyvault.vaults` counts as malformed in both tables, so not as missing.
- `null`, `true`, `false` and values of another simple type are in the inventory and are decided from the value.
- Other gaps, and gaps of other subscriptions, change nothing.

**Limit:** one malformed field of any vault, also a tag, makes the vaults without the setting in that subscription unknown and not flagged. The finding is
incomplete then. To be exact, the collector has to name the vault and the field, which is a separate change without an assignment.

## To watch

The collector uses the stable version `2024-11-01`. Microsoft retires preview versions and
[has postponed the retirement of stable ones](https://learn.microsoft.com/en-us/azure/key-vault/general/whats-new). There is no action now.
