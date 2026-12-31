# Requirement for the rule writer: Key Vault purge protection

[Programme charter](../pci-programme/spec.md) · [Writer requirements](rule-writer-requirements.md) · [Ticket 21](issues/21-compute-storage-vault-rules.md)

Date: 2026-12-31. Status: part 1 is approved by the owner and not assigned. Part 2 waits for the owner.

An independent writer changes `piarun/rules/azure/vault.py` and its tests, under the [writer requirements](rule-writer-requirements.md). The writer opens
only what they allow. No other rule, no collector and no rule ID changes.

## Facts

Read on 2026-12-31 in Microsoft's documentation, not checked against a live tenant:

| Subject | Fact | Source |
| --- | --- | --- |
| `enablePurgeProtection` | It is off unless somebody turns it on, and it cannot be turned off again. The API does not accept `false`. So a vault without the protection has no value. | [Vaults, List By Subscription](https://learn.microsoft.com/en-us/rest/api/keyvault/keyvault/vaults/list-by-subscription?view=rest-keyvault-keyvault-2024-11-01), [soft delete](https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview) |
| `enableSoftDelete` | It is on by default for new vaults and cannot be turned off again. Vaults without it can still exist. Purge protection works only together with it. | The same pages |
| `enableRbacAuthorization` | A vault where it is `null` uses access policies, as with `false`. | [Default access model](https://learn.microsoft.com/en-us/azure/key-vault/general/access-control-default) |

## Part 1, approved: `azure.key-vault.purge-protection-disabled`

| `enablePurgeProtection` of a vault that was read | Outcome |
| --- | --- |
| `true` | Secure |
| Missing or `null` | **Insecure** (today: unknown) |
| `false` | Insecure |
| Another type, or a value that the collector left out as malformed | Unknown |

- A vault that could not be read has no item, and its gap makes the finding incomplete, as today.
- The evidence says that Azure reported no value. It does not say `false`.
- Tests use answers in the form of ARM through the real collector, also for the malformed value. Without them, a dropped value would look like a missing one.

**Risk today:** probably most vaults without the protection are unknown and not flagged. Somebody with the right to purge can delete such a vault and its
keys for good before the retention period ends.

## Part 2, proposed: not to be written before the owner approves it

- **Soft delete.** If `enableSoftDelete` is `false`, the outcome of the same rule is insecure, also with purge protection, because the protection has no
  effect then. A missing value changes nothing.
- **Access model.** `azure.key-vault.legacy-authorization-mode`: missing or `null` has the same outcome as `false`. Its level stays "review".

## To watch

The collector uses the stable version `2024-11-01`. Microsoft retires preview versions and
[has postponed the retirement of stable ones](https://learn.microsoft.com/en-us/azure/key-vault/general/whats-new). There is no action now.
