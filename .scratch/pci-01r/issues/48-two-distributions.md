# 48 — Two distributions

Status: needs-triage
Phase: PCI-08. Size: L. Blocked by: [47](47-scan-application.md), [46](46-large-reports.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

AWS can be delivered without inherited files, and no provider is lost.

## Scope

- Two profiles of one codebase, built from one commit with one version, engine, viewer and test suite: `piarun` with AWS; a compatibility distribution with the inherited adapters and pages of the other providers.
- The source distribution of `piarun` contains only its own tests, tools and documents. Inherited ones stay in the repository until PCI-11.
- Dependencies for each. Install and selection scripts for both.
- E-64: parallel [PCI-10A](58-kubernetes-evaluation.md) development stays isolated from these packaging changes. The AWS-only profile excludes the new KSPM code, SDK and dependencies; integrate the replacement separately only after [ticket 49](49-aws-gate.md) passes.

Not in scope: removal of a provider.

## Tests

- Each alone, both together, upgrade from the present wheel, rollback.
- Verify the AWS-only installed artefacts do not include or require new KSPM components or dependencies.

## Acceptance

- An AWS scan works with `piarun` alone; Azure and Google Cloud scans work with both.
- The `scout` commands work as today.

## Rollback

Reinstall the former version with `scripts/select-scanner.ps1`.
