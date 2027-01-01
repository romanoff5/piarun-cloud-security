# 47 — Scan stages and command line

Status: needs-triage
Phase: PCI-08. Size: L. Blocked by: [31](31-aws-catalogue-switch.md), [38](38-rulesets-profiles-filters.md), [45](45-exports-history.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Independent code runs a scan from the options to the report.

## Scope

- Named stages with one place for errors and exit codes; one definition of the options, which are repeated in six places today.
- `run` and `run_async` keep their parameters until PCI-11.

Not in scope: new options.

## Tests

- Every flag and exit code from the contract description; cancellation in each stage; a failure in each stage.

## Acceptance

- `scout` and the new command give the same results.
- No module of the `piarun` scan path imports inherited code.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.

## Readiness for implementation

- Tickets 31 and 38 are done. Ticket 45 has a local implementation. Wait for its viewer coordination and formal
  acceptance before claiming this ticket. The PCI-08 phase also requires PCI-07 acceptance.
- Use the committed results reader and writer, the ticket 44 report service and the ticket 45 independent report
  functions as existing boundaries. Inventory the current command definitions, `run` and `run_async` callers, and
  exit codes against the [external contracts](../../../docs/pci/PCI-01/PCI-01-TARGET-ARCHITECTURE.md#contracts).
- Start with synthetic failure and cancellation cases at each named stage. Preserve the `scout` bridge and isolate
  provider construction in the scan path. Validate equivalent CLI outcomes and the dependency boundary before any
  default switch. No implementation or packaging switch has started.
