# 28 — Installed Azure artifact and package boundaries

Status: needs-triage
Isolated status: combined package metadata checked. Separate installed artifact proof is blocked by ticket 48.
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

## 2027-01-01 checkpoint

The existing [build metadata](../../../pyproject.toml) defines a single `ScoutSuite` distribution with both source trees, the legacy
CLI/report entry points and combined requirements. Two targeted cases in [test_packaging.py](../../../tests/test_packaging.py)
passed for requirement metadata and source package discovery. The local branch and tracked-artifact inventory found no ticket 48
outputs. A by-hand source package subset cannot prove the required published package boundary.
[Ticket 48](../../pci-01r/issues/48-two-distributions.md) must supply the actual distribution profiles for isolated
install, upgrade, rollback, license/notice inventory and absence checks.
