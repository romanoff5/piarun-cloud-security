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

Done on 2027-01-01, by the owner's completion task. `--rule-profile FILE` of the opt-in command turns on the 36 policy-dependent rules and, by name, the
optional reads. The report keeps the file, so a replay uses the same one. See the [guide](../../../docs/wiki/Azure-Authentication-and-Permissions.md#rule-profile)
and the [example](../../../docs/azure/rule-profile-example.json). No permission was added to the baseline. Management group scopes stay out of the file.

## Acceptance

Each candidate has a decision, intended evidence, permission delta and dependency. No candidate becomes accepted coverage just from a ticket, and no follow-up blocks the initial AWS gate or approved Azure scope.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
