# 32 — Evaluate uncovered service and cloud scope

Status: needs-triage
Phase: PCI-09A
Parent: [50](../../pci-01r/issues/50-azure-foundation.md)
Blocked by: [02](02-coverage-requirements.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Independently preparable. Implementation or new tests before ticket 49 require the proposed exception and explicit assignment.

## Scope

Prioritize additional coverage candidates described in the coverage matrix. Evaluate owner demand, source availability, API support, least privilege and independent provenance.

## Evidence and tests

Write separate scope proposals for Azure Policy, AKS ARM only, sovereign environments, PIM, and eligible networking/data/services. Keep KSPM and AWS scope independent.

## User-facing Azure policy proposal

The 36 policy-dependent rules use the typed [programmatic profile](../coverage.md#rule-inventory-and-policy-activation).
Propose a versioned user profile format and opt-in command selection, with validated thresholds, IDs and explicit optional
read requirements. Define how replay selects the same policy revision and how reports retain enough safe metadata to identify it.
Obtain approval for any new grants or interface commitments. Keep the approved baseline and compatibility routes as the defaults.
This proposal does not gate the accepted isolated source scope or the baseline artifact criteria.

## Acceptance

Each candidate has a decision, intended evidence, permission delta and dependency. No candidate becomes accepted coverage just from a ticket, and no follow-up blocks the initial AWS gate or approved Azure scope.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
