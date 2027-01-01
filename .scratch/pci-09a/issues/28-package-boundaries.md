# 28 — Installed Azure artifact and package boundaries

Status: needs-triage
Isolated status: installed Azure artifact proof pending. The production boundary still depends on ticket 48 artifacts.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [04](04-sdk-api-foundation.md), [27](27-cli-report-compatibility.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

## Scope

In the isolated worktree, prepare an Azure profile prototype and validate wheel/metadata behavior. Reconcile proposed release packaging with ticket 48 after gate.

## Evidence and tests

Inventory artifacts, dependency tree and imported/runtime/data paths. Review licences and notices. Use identical clean environment inputs for AWS-only absence proof when ticket 48 artifact exists.

## Acceptance

Azure and compatibility install/upgrade/smoke runs succeed on claimed matrix. AWS-only wheel, sdist, image and reports exclude new Azure code and dependencies. Missing ticket 48 artifacts leave production package acceptance pending.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
