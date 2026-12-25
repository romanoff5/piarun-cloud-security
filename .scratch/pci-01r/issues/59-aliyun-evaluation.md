# 59 — Alibaba Cloud: evaluation

Status: needs-triage
Phase: PCI-10B. Size: S. Blocked by: nothing.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The owner can decide what happens to Alibaba Cloud support.

## Scope

- 18 rule files and 2,045 upstream lines, no test. Ten SDK packages.
- Use and demand, state of the SDK, quality of results with synthetic data, cost of each option.
- Options: replace, keep in the compatibility distribution, retire.

## Tests

- An import test and one synthetic scan, so that the present state is known.

## Acceptance

- A recommendation with reasons.
- **No code is removed.** Retirement needs explicit approval, a notice and a last supporting release.

## Rollback

Not applicable; no product change.
