# 99 — The new engine is the default

Status: done
Phase: PCI-04. Size: S. Blocked by: [95](95-compare-both-engines.md), [97](97-evidence-by-service.md), approval of all differences. Session: any.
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

## Result (2026-12-26)

Done in `4103175ce`. `piarun` was the default, `--engine inherited` and the parameter `engine` of `run` and `run_async` were the way back (E-48). The report names the engine, and a comparison of reports with different engines warns.
By decision of the owner (E-49) tickets [100](100-remove-the-old-evaluation.md) and [101](101-remove-the-old-rule-loading.md) followed at once, with one full CI for all three. So this commit is the last one with both engines.

- For users: [rule-engine.md](../../../docs/rule-engine.md). The default output was recorded again; only the name of the engine changed.
- Budgets: the new engine was measured as part of the scan, the inherited one beside it.
