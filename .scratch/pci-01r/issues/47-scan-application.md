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

Revert to the prior validated version during migration. No inherited runtime bridge is shipped in the target independent distribution.

## Readiness for implementation

- Tickets 31, 38 and 45 have cleared this ticket's direct dependencies. The [PCI-08 phase](../../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-08-application-and-packaging---effort-l)
  also requires PCI-07 acceptance. [42](42-resource-renderer.md), [43](43-finding-pages.md) and [46](46-large-reports.md) remain open.
- Use the committed results reader and writer, the ticket 44 report service and the ticket 45 independent report
  functions as existing boundaries. Inventory the current command definitions, `run` and `run_async` callers, and
  exit codes against the [external contracts](../../../docs/pci/PCI-01/PCI-01-TARGET-ARCHITECTURE.md#contracts).
- Start with synthetic failure and cancellation cases at each named stage. Preserve the `scout` bridge and isolate
  provider construction in the scan path. Validate equivalent CLI outcomes and the dependency boundary before any
  default switch. No implementation or packaging switch has started.


## Single distribution decision (2027-01-01)

Remove the requirement to execute legacy providers in the target runtime. Preserve supported AWS CLI contracts and historical report reading; unsupported providers must fail explicitly. Do not remove shared code needed by tickets 42/43 before their acceptance.
