# 58 — Kubernetes: evaluation

Status: needs-triage
Phase: PCI-10A. Size: S. Blocked by: nothing.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The owner can decide what happens to Kubernetes support.

## Scope

- 174 rule files and 10,575 upstream lines, no test. Shares authentication with AWS, Azure and Google Cloud. 129 rule files are enabled by default; many repeat the same check for each kind of workload.
- Use and demand, state of the SDK, quality of results with synthetic data, cost of each option.
- Options: replace, keep in the compatibility distribution, retire.

## Tests

- An import test and one synthetic scan, so that the present state is known.

## Acceptance

- A recommendation with reasons.
- **No code is removed.** Retirement needs explicit approval, a notice and a last supporting release.

## Rollback

Not applicable; no product change.
