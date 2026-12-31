# 08 — Microsoft Entra ID collector

Status: needs-triage
Isolated status: validated offline for the supported Entra reads; directory visibility gaps remain
Phase: PCI-09A
Parent: [51](../../pci-01r/issues/51-azure-collectors-1.md)
Blocked by: [02](02-coverage-requirements.md), [06](06-subscription-discovery.md), [07](07-collection-runtime.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

Read Graph v1.0 users/guests, groups, apps and service principals with scoped select and verified consent. Add authorization policy, directory roles and Conditional Access as separately permissioned capabilities.

## Evidence and tests

Preserve tenant/object IDs, role scope and safe app credential expiry metadata if operation permits. Verify hidden members and partially visible principals. Keep MFA/CA/PIM claims limited to observed settings.

## Acceptance

Contract covers delegated and app-only reads, Graph pages and limited responses, guest/application identity, denied CA and invalid tenant links. No beta-only field, auth method or credential contents.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
