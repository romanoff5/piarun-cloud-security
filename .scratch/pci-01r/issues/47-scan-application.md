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
