# PCI-01 Acceptance report

Revision 2, 2026-12-25. **PCI-01: PASS. PCI-01R: PASS**, waiting for the owner's approval of the roadmap.
Specifications: [PCI-01](../../../.scratch/pci-01/spec.md), [PCI-01R](../../../.scratch/pci-01r/spec.md), [charter](../../../.scratch/pci-programme/spec.md).
PASS means that the analysis and planning are complete. It does not mean that the product is independent; today it is not.

## Criteria of PCI-01

| Criterion | Result | Evidence |
|---|---|---|
| Precise baseline | PASS | Commit, tree, branch, remote and drift in the [analysis](PCI-01-PROVENANCE-ANALYSIS.md#baseline). During the work `main` moved to `c29b68dff`, which only adds the charter |
| Defensible upstream reference | PASS | Direct ancestor `7909f2fc6`, head of upstream `master` when checked |
| Inventory of material components | PASS | 2,262 of 2,262 tracked files in the [inventory](PCI-01-PROVENANCE-INVENTORY.csv), 20 components |
| Classifications with evidence | PASS | Rule, measured shares and confidence for each file; 10 files with low or unknown confidence are marked |
| Reproducible metrics | PASS since revision 2 | [Commands](PCI-01R-RECONCILIATION.md). In revision 1 the counts of rules, imports and tests came from uncommitted scripts, so PASS was only partly right |
| Architecture and data flows | PASS | [Architecture](PCI-01-CURRENT-ARCHITECTURE.md), traced with synthetic data |
| Dependency map | PASS | [Map](PCI-01-DEPENDENCY-MAP.md) |
| Justified dispositions | PASS | End state, interim decision and phase for [each component](PCI-01-COMPONENT-ASSESSMENT.md) |
| Behavioural contracts | PASS | [Contracts](PCI-01-CURRENT-ARCHITECTURE.md#life-of-a-scan), [identifiers](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity), [canonical comparison](PCI-01-REGRESSION-READINESS.md#canonical-comparison) |
| Regression assessment | PASS | [Readiness](PCI-01-REGRESSION-READINESS.md) |
| Licence inventory | PASS | [Assessment](PCI-01-LICENCE-ASSESSMENT.md). Eleven questions stay open and are named; the specification asks for the inventory, not for answers |
| Target architecture | PASS | [Architecture and alternatives](PCI-01-TARGET-ARCHITECTURE.md) |
| Dependency-aware roadmap | PASS | [PCI-02 to PCI-12](PCI-01-ROADMAP.md); waits for the owner's review |
| Behaviour and concurrent work preserved | PASS | No change in `ScoutSuite/`, `tests/`, CI, rules or packaging. Both synchronizations were fast-forwards without conflicts |
| Mandatory gates unchanged | PASS | No gate was edited. Full CI passed on the PCI-01 commit |
| Public confidentiality | PASS | Synthetic identifiers only; one item is described in general terms (D-09) |

## Criteria from the charter

| Criterion | Result | Evidence |
|---|---|---|
| Charter is part of audit, architecture, strategy, licensing and roadmap | PASS | Links and reconciled texts in each document |
| Path to replacement for all inherited components | PASS | 1,496 files with 59,871 upstream lines assigned to phases |
| Later specifications refer to the charter | PASS | Rule in the [tracker](../../agents/issue-tracker.md) and in the roadmap; the [PCI-02 proposal](../../../.scratch/pci-02/spec.md) and all 61 tickets link it |
| Technical independence and licensing autonomy as separate questions | PASS | PCI-12 |
| Final acceptance of the programme | NOT APPLICABLE | Belongs to PCI-12 |

## Criteria of PCI-01R

The thirteen requirements and where each is met: [specification](../../../.scratch/pci-01r/spec.md#requirements-and-where-they-are-met).

| Criterion | Result |
|---|---|
| Figures have one source, and old and new values are shown | PASS |
| Requirements 1 to 13 are answered | PASS; the content is a proposal until the owner approves it |
| No change of production behaviour, tests, gates, license or providers | PASS: `ScoutSuite/`, `tests/`, `.github/`, `pyproject.toml`, `LICENSE` and `NOTICE.md` are unchanged |
| PCI-02 has not started | PASS: only its specification exists |

## Checks

| Check | Result |
|---|---|
| Offline CI and advisories on the audited commit and on the PCI-01 commit | Passed. Some gates run only in some jobs: [table](PCI-01R-RECONCILIATION.md#ci-evidence) |
| CI on the PCI-01R commit | Runs after the push; not part of this report |
| 137 targeted offline tests on the laptop, PCI-01 | 136 passed, 1 failed: `test_provider_import_and_structural_contract[gcp]`, because the local Python has no `pkg_resources`. It passes in CI |
| Tests that read documents, tools or product names, PCI-01R | 100 passed. The two long-name JSON limit cases that Windows refuses were not in this selection |
| `test_characterization.py` on the laptop | Not run, same reason as above; part of the passed CI |
| Synthetic probes for D-01 to D-06 and D-08; performance three times without other work | Done under the offline guard |
| `flake8` 7.5.0 on both tools | No findings |
| Inventory and metrics made by the committed tools | Done; the figures in the documents were compared with them |

### Review passes of PCI-01R

Both were made in the same session as the documents, with different methods. They are not a review by another person.

| Pass | Method | Found and repaired |
|---|---|---|
| 1, figures and structure | A script compared every number of three or more digits in the documents and tickets with the metrics and the inventory. Numbers without a match were computed again or traced to their source. It also checked the size table, outdated values, links, anchors, tables, identifiers and the order of the 61 tickets | One copying error of revision 1 (13,694), one number of templates, one source that was not named (56,024) |
| 2, content | The documents were read against the thirteen requirements, the charter and each other; paragraph numbers were compared with the text of the judgment | Tests of PCI-02A could start before governance; tickets for rules waited for the whole of PCI-05, against the roadmap; the ticket for resource pages included pages that belong to other phases; ticket 07 named services without inherited rules; the AWS gate examined source distributions that would still contain inherited documents; it was not said when the 83 inherited test files go |

After the second pass the checks of the first were repeated without a finding.

## Limits

- The full suite was not run on the laptop, by the owner's rule.
- `docker/.env` and one source file named `secrets.py` are excluded by `AGENTS.md`. Early tool runs and a text search over `docker/` had read them; nothing was recorded
  beyond line counts. The tools now [leave them out](PCI-01R-RECONCILIATION.md#excluded-paths) before Git compares anything.
- Performance: one computer, synthetic AWS data, seven services. The viewer in the browser was not measured.
- Laws were read in the original. The conclusions are engineering reading, not legal advice.
- Effort, risk and priority are judgements.

## Changed files

- PCI-01: twelve files in `docs/pci/PCI-01/`, `tools/pci_provenance.py`, the tracker document, the specification, the ticket, `MODERNIZATION_PROGRESS.md`.
- PCI-01R: all twelve files revised; new `PCI-01-METRICS.json`, `PCI-01R-RECONCILIATION.md`, `PCI-01R-DECISION-LOG.md`, `tools/pci_metrics.py`; `tools/pci_provenance.py`
  without excluded paths; `.scratch/pci-01r/` with 61 tickets, `.scratch/pci-02/spec.md`, `MODERNIZATION_PROGRESS.md`.

## Blockers

None. The next phases wait for the [approvals](PCI-01R-DECISION-LOG.md#approvals-needed).
