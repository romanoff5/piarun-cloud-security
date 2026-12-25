# 99 — The new engine is the default

Status: needs-triage
Phase: PCI-04. Size: S. Blocked by: [95](95-compare-both-engines.md), [97](97-evidence-by-service.md), [98](98-proof-of-a-finding.md), approval of all differences. Session: any.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Scans use the new engine, and the inherited one can still be selected.

## Scope

- The default of the option changes. The report names the engine.
- Documentation for users: what is different, and how to go back.
- Saved reports: `--update` and comparison between runs of both engines.

## Tests

- Full CI, budgets, browser checks, installed wheel.
- A scan with each engine, and a change of the engine between two runs.

## Acceptance

- No difference without approval. Going back needs the option only, no other installation.

## Inherited lines

None.

## Rollback

Select the inherited engine, or revert the commit.
