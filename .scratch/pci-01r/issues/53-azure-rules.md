# 53 — Azure: rules

Status: needs-triage
Isolated status: development closed at 64 independent rules, with 28 enabled by the opt-in command. The owner accepted the independent source and behavior review. Historical decisions, installed artifacts, source-integration gates and formal acceptance remain open.
Phase: PCI-09A. Size: L. Blocked by: [51](51-azure-collectors-1.md), [52](52-azure-collectors-2.md).
Approval: As for the foundation ticket.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

Under PCI-09A-01 and explicit assignment, a separate writer may develop rules for independently specified capabilities after the corresponding
collector contract is accepted in `ticket-50`. Both collector parents remain required for parent acceptance. Only verified equivalence keeps an
exception association. Changed, historical-only and added rules have explicit dispositions. Independent artefact evidence, ticket 49 and owner switch approval remain necessary for production activation, supported-distribution inclusion and any default change. Inactive source integration is separated from activation by the 2027-01-02 owner decision. See the [child plan](../../pci-09a/execution.md).

## Goal

Account for 81 inherited rule IDs. Keep historical IDs and exceptions available on the compatibility route. Use independent conditions,
texts and evidence policies for the approved replacement profile, with explicit dispositions for each historical ID and behavior.

## Scope

- The [historical crosswalk](../../pci-09a/legacy-rules.md#current-dispositions) and [coverage matrix](../../pci-09a/coverage.md) record the
  isolated catalogue, approved changes and remaining mappings. The Storage HTTPS alias is the only verified historical exception mapping.

## Tests

- Four cases for each rule; canonical comparison.

## Acceptance

- No inherited condition or text in the independent artifact. Retirement of the compatibility artifact is a separate switch decision.
- The artefact checks of the AWS gate pass for the distribution of this provider.

## Rollback

Select the former ruleset version.
