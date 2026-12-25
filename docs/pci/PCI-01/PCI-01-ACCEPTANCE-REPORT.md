# PCI-01 Acceptance report

**Final status: PASS.** Date: 2026-12-25. [Specification](../../../.scratch/pci-01/spec.md), [charter](../../../.scratch/pci-programme/spec.md).
PASS means that the analysis is complete. It does not mean that the product is independent; today it is not.

## Criteria of the specification

| Criterion | Result | Evidence |
|---|---|---|
| Precise baseline | PASS | Commit, tree, branch, remote and drift in the [analysis](PCI-01-PROVENANCE-ANALYSIS.md#baseline). During the work `main` moved to `c29b68dff`, which only adds the charter |
| Defensible upstream reference | PASS | Direct ancestor `7909f2fc6`, head of upstream `master` when checked |
| Inventory of material components | PASS | 2,262 of 2,262 tracked files in the [inventory](PCI-01-PROVENANCE-INVENTORY.csv), 20 components |
| Classifications with evidence | PASS | Rule, measured shares and confidence for each file; 11 files with low or unknown confidence are marked |
| Reproducible metrics | PASS | [Command and method](PCI-01-PROVENANCE-ANALYSIS.md#method); second method within 3% |
| Architecture and data flows | PASS | [Architecture](PCI-01-CURRENT-ARCHITECTURE.md), traced with synthetic data |
| Dependency map | PASS | [Map](PCI-01-DEPENDENCY-MAP.md) |
| Justified dispositions | PASS | End state, interim decision and phase for [each component](PCI-01-COMPONENT-ASSESSMENT.md) |
| Behavioural contracts | PASS | [Contracts](PCI-01-CURRENT-ARCHITECTURE.md#life-of-a-scan), [identifiers](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity), [canonical comparison](PCI-01-REGRESSION-READINESS.md#canonical-comparison) |
| Regression assessment | PASS | [Readiness](PCI-01-REGRESSION-READINESS.md) |
| Licence inventory | PASS | [Assessment](PCI-01-LICENCE-ASSESSMENT.md). Eight questions stay open and are named; the specification asks for the inventory, not for answers |
| Target architecture | PASS | [Architecture and alternatives](PCI-01-TARGET-ARCHITECTURE.md) |
| Dependency-aware roadmap | PASS | [PCI-02 to PCI-12](PCI-01-ROADMAP.md); waits for the owner's review |
| Behaviour and concurrent work preserved | PASS | No change in `ScoutSuite/`, `tests/`, CI, rules or packaging. Both synchronizations were fast-forwards without conflicts |
| Mandatory gates unchanged | PASS | No gate was edited |
| Public confidentiality | PASS | Synthetic identifiers only; one item is described in general terms (D-09) |

## Criteria from the charter

| Criterion | Result | Evidence |
|---|---|---|
| Charter is part of audit, architecture, strategy, licensing and roadmap | PASS | Links and reconciled texts in each document |
| Path to replacement for all inherited components | PASS | 1,497 files with 59,490 upstream lines assigned to phases |
| Later specifications refer to the charter | PASS | Rule in the [tracker](../../agents/issue-tracker.md) and in the roadmap. No later specification exists yet |
| Technical independence and licensing autonomy as separate questions | PASS | PCI-12 |
| Final acceptance of the programme | NOT APPLICABLE | Belongs to PCI-12 |

## Checks

| Check | Result |
|---|---|
| Offline CI and advisories on the audited commit | Passed on GitHub |
| 137 targeted offline tests on the laptop | 136 passed, 1 failed: `test_provider_import_and_structural_contract[gcp]`, because the local Python has no `pkg_resources` |
| Tests that read documents, tools or product names, after the change | 73 passed, 2 errors: Windows refuses the very long test name of two JSON limit cases. The same happens without this change |
| `test_characterization.py` on the laptop | Not run, same reason; part of the passed CI |
| Six synthetic probes, performance measurement | Done under the offline guard |
| `flake8` 7.5.0 on the new tool | No findings |
| Links, anchors, tables and identifiers in the documents | No problems |
| Full CI on the PCI-01 commit | Not run: the commit is local. It adds documents and one tool |

## Limits

- The full suite was not run on the laptop, by the owner's rule.
- `docker/.env` and one source file named `secrets.py` were not read by the final tool, because `AGENTS.md` excludes such names. Earlier tool runs and a
  text search over `docker/` had included them; nothing from them was recorded beyond line counts.
- Performance numbers are single runs with other work in parallel.
- The text of judgment C-406/10 could not be loaded.
- Scores, effort and risk levels are judgements.

## Changed files

- New: twelve files in `docs/pci/PCI-01/`, `tools/pci_provenance.py`.
- Changed: `docs/agents/issue-tracker.md`, `.scratch/pci-01/spec.md` (reference to the charter), the ticket, `MODERNIZATION_PROGRESS.md`.

## Blockers

None for PCI-01. PCI-02 waits for the owner's review of the roadmap.
