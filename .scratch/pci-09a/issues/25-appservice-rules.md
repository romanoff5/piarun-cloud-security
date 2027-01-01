# 25 — App Service rules

Status: needs-triage
Isolated status: implemented and verified offline (5 rules, 3 enabled by the opt-in baseline and 2 policy-dependent). Historical dispositions are in the [crosswalk](../legacy-rules.md#current-dispositions). See the [rule review](../rule-review.md).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [02](02-coverage-requirements.md), [19](19-appservice-collector.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Write independent rules for site/SCM HTTPS and TLS, publishing authentication, identity, restricted access and supported runtime. Keep tenant or application policy-specific rules conditional.

## Evidence and tests

Use a dated official runtime support catalog and explicit slot applicability. Preserve historical runtime ID spelling in its mapping and address overlaps.

## Acceptance

Four-case rules include denied safe auth evidence and unsupported runtime/slot, distinct protocol and ID behavior, and no alert derived from guessed or secret-bearing configuration.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
