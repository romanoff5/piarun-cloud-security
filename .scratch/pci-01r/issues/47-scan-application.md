# 47 — Scan stages and command line

Status: ready-for-agent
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

- During migration, the existing and independent commands produce equivalent canonical AWS results; no legacy command is required in the target distribution.
- No module of the `piarun` scan path imports inherited code.

## Rollback

Revert to the prior validated version during migration. No inherited runtime bridge is shipped in the target independent distribution.

## Readiness for implementation

- Tickets 31, 38 and 45 have cleared this ticket's direct dependencies. The [PCI-08 phase](../../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-08-application-and-packaging---effort-l)
  also requires PCI-07 acceptance.
- **State on 2027-01-02:** the owner wants this ticket next, so it is ready for an implementation in isolation, on a branch of its own. [43](43-finding-pages.md) is done. The
  report limits of [46](46-large-reports.md#acceptance-checked-2027-01-02) are in `main`, and that ticket is done. [42](42-resource-renderer.md) is done (E-119), and its removal step belongs to PCI-11.
  **The default switch stays blocked** until the owner accepts PCI-07. Its only open ticket is [129](129-remove-old-frame.md), the removal of the unused former frame, which waits for the owner's word. Nothing of this ticket has started.
- Use the committed results reader and writer, the ticket 44 report service and the ticket 45 independent report
  functions as existing boundaries. Inventory the current command definitions, `run` and `run_async` callers, and
  exit codes against the [external contracts](../../../docs/pci/PCI-01/PCI-01-TARGET-ARCHITECTURE.md#contracts).
- Start with synthetic failure and cancellation cases at each named stage. Keep the existing bridge only as a temporary migration verification boundary and isolate
  provider construction in the scan path. Validate equivalent CLI outcomes and the dependency boundary before any
  default switch. No implementation or packaging switch has started.


## Single distribution decision (2027-01-01)

Remove the requirement to execute legacy providers in the target runtime. Preserve supported AWS CLI contracts and historical report reading; unsupported providers must fail explicitly. Do not remove shared code needed by tickets 42/43 before their acceptance.

## Implementation requirements and acceptance matrix (2027-01-01)

- Inventory existing CLI flags, aliases, defaults, validation, exit codes, output contracts and programmatic callers before changes. Use one authoritative option definition. Preserve supported AWS contracts and run/run_async signatures until an approved migration; no new options in scope.
- Define explicit typed boundaries for configuration/provider validation, authentication/provider factory, collection, normalisation/assessment, persistence and report generation. Reuse accepted engine, reader/writer and report services; do not rewrite independent code. Keep SDK calls inside provider adapters and avoid global credential state.
- Register AWS only in the initial independent runtime. Provide extension boundaries for Azure and Kubernetes without importing, registering or packaging them before ticket 49 and their acceptance gates. Reject unsupported providers explicitly before authentication, SDK construction or network access.
- Centralise error classification and exit-code mapping against the external contract. Preserve partial evidence and collection gaps without reporting false success. Test denied access, throttling, malformed data, unsupported services, persistence and rendering failures, and deterministic stage ordering.
- Define cancellation and cleanup for each stage, including async cancellation, SIGINT and SIGTERM where supported; verify platform-specific behaviour, bounded tasks, client/session/file cleanup, atomic persistence and no orphan processes. Preserve prior reports on failed writes.
- Use synthetic fixtures and mocked authentication/SDK transports with offline isolation. Verify every supported flag, default, invalid combination, exit code, repeated invocation, sync/async equivalence, stage failure and cancellation. Verify canonical results and report compatibility, including ticket 46 large-report cases. Diagnostic logs must not disclose credentials or confidential evidence.
- Check direct, transitive and dynamic imports and runtime entry points for inherited dependencies using static and isolated execution checks. Preserve architecture ratchet, provenance and security gates. Record commands, versions, outcomes and remaining limitations; no default switch until PCI-07 acceptance and all applicable gates pass.

## Migration and downstream handoff

The scout command comparison and bridge are temporary migration verification only, not a target runtime or distribution requirement. Use synthetic canonical equivalence for supported AWS contracts; retain no inherited bridge in the independent artifacts. Historical report compatibility must use independent readers. Deliver the provider registry, CLI contract, runtime dependency inventory and clean-install test inputs to [48](48-two-distributions.md). Record any tracked migration-only code, removal dependencies and provenance for PCI-11; supply entry-point/import/artifact inventory and positive-control evidence to PCI-12. Preserve mandatory notices; no history rewrite or attribution removal is authorised.
