# 21 — Compute, Storage and Key Vault rules

Status: needs-triage
Isolated status: implemented and verified offline (15 rules, 5 enabled by the opt-in baseline and 10 policy-dependent). Historical dispositions are in the [crosswalk](../legacy-rules.md#current-dispositions). See the [rule review](../rule-review.md). Two Key Vault rules changed later, see the [requirement](../key-vault-rule-requirement.md). A third followed, see its [requirement](../key-vault-network-rule-requirement.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [02](02-coverage-requirements.md), [11](11-compute-collector.md), [12](12-storage-collector.md), [13](13-keyvault-collector.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Write independent encryption, anonymous/public access, secure transport, recovery and least-privilege rules with approved CMK and role context.

## Evidence and tests

Distinguish encryption mechanisms and network/account/container scopes. Assign a dated supported posture catalog where needed. Separate review-only evidence from flagged rules.

## Acceptance

Each rule passes four-case coverage and safe evidence checks. Compare historical IDs, exception effects and applicability with independent expected outcomes; newly changed predicates have a separately versioned identity.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
