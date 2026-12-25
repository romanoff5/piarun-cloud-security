# PCI risk register

Revision 2, 2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md).

`D-` numbers: [architecture](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity). `L-` numbers: [licence assessment](PCI-01-LICENCE-ASSESSMENT.md#open-questions).
Impact and likelihood are judgements: High, Medium, Low.

| ID | Component | Risk | Impact | Likelihood | Mitigation | Prerequisites | Residual |
|---|---|---|---|---|---|---|---|
| R-01 | Provider base, C03 | A failing collector is lost and the scan reports success (D-01) | High | Low | Read every task result and record a gap in PCI-02A | Owner's approval | Low |
| R-02 | Rules of other providers, C12 | Missing values count as clean (D-02) | High | High | Mark missing values in PCI-02A; four outcomes in PCI-04. Until then treat clean results of these providers as unproven | Owner's approval | Medium until PCI-09A, PCI-09B |
| R-03 | `--update` | Gaps disappear (D-04) | High | Medium | Carry gaps over in PCI-02A; until then do full scans | Owner's approval | Low |
| R-04 | Results writer, C14 | Truncated results and lost earlier file (D-03) | Medium | Low | Write to a temporary file, check it, then replace, in PCI-02A | Owner's approval | Low |
| R-05 | Item paths | False changes; an exception can hide another object (D-05, D-06) | High | Medium | Stable order and an additional content key in PCI-02A; until then review exceptions on items with a number in the path | Owner's approval | Low |
| R-06 | Regression tests | Tests break with the implementation or repeat its errors | High | High | Contract tests with independent expected results | PCI-02 | Medium |
| R-07 | Independence | Replacement transforms the inherited code instead of being written from sources, by a person or an AI tool | High | High | Independence standard, ledger with exposure, separate sessions for texts, templates and conditions | PCI-02 ticket 01 | Medium: one maintainer |
| R-08 | Independence | Doubts about rights are found after much work is done | High | Medium | Record sources from the first test; describe formats from observation; review L-06, L-07, L-08 and L-11 during the programme, not at its end | PCI-02 ticket 01 | Medium |
| R-09 | Local code, P4 | Taken as independent without review | High | Medium | Review for each module; import check | PCI-03 | Medium |
| R-10 | Repository, source distributions, containers | Missing BSD notice; license combination (L-02, L-04) | Medium | Medium | Restore the notice or replace the files; publish no images | Owner, lawyer | Low |
| R-11 | Delivered HTML reports | Notices not sufficient (L-03, L-09) | Medium | Medium | Add license text and asset notices to reports; legal answer | Owner, lawyer | Low |
| R-12 | Azure, GCP | Old SDKs, unmaintained packages, accepted advisory until 2027-03-31 | Medium | High | Optional extras; owner's decision before that date | Owner | Medium until PCI-09A, PCI-09B |
| R-13 | Four small providers | Work spent on, or removal of, something whose use is unknown | Medium | Medium | Evaluate each (PCI-10A to PCI-10D); nothing is removed without approval | Owner | Low |
| R-14 | Programme | Effort is larger than one maintainer can give; two engines stay for long | High | High | Each phase is useful alone; decision point at the AWS gate; small tickets | - | Medium |
| R-15 | Feature work | New features extend inherited files while they are replaced | Medium | High | New work in the new package after PCI-03; ratchet | PCI-03 | Low |
| R-16 | Migration | Old reports, exceptions or IDs stop working | High | Low | External contracts stay stable; old reports as fixtures | PCI-02 | Low |
| R-17 | Provenance measure | Wrong category for a file | Low | Medium | Two methods agree within 3%; uncertain files marked; repeat in PCI-12 | - | Low |
| R-18 | Deferred provider | Diagnostic values kept that evidence rules exclude (D-09) | Medium | Medium | Reported to the owner; small fix in PCI-02A | Owner's approval, because the provider is frozen | Low |
| R-19 | Tests | An old test is deleted and its coverage is lost | High | Medium | Proof of equal coverage by injected faults before deletion | PCI-02 | Low |
| R-20 | PCI-02A | A repair changes results in an unexpected way | Medium | Medium | One defect for each ticket; canonical and golden comparison; announced changes | - | Low |
| R-21 | AWS gate | Inherited files reach a delivered artefact although nothing imports them | High | Medium | The gate examines files of wheel, source distribution, image and report | PCI-08 | Low |
| R-22 | Reporting | The new report looks or behaves differently, or loses fields | Medium | High | Reference images, field lists, budgets, old reports in CI | PCI-07 | Medium |
| R-23 | Audit tools | A tool reads excluded paths | Medium | Low | Excluded paths are not in the compared trees; reading them raises an error | - | Low |
| R-24 | AWS rules | Known gaps between rules and documentation give false clean results. The three of level "danger" are repaired, 15 are open ([list](../PCI-02/DISAGREEMENTS.md)) | High | Medium | Owner decides which are repaired before PCI-06; until then the list is the warning | Owner | Medium |
| R-25 | Architecture | Limits for JavaScript functions and the direction of dependencies are checked by hand only | Medium | Medium | [Ratchet](../PCI-02/ARCHITECTURE-RATCHET.md) for size and Python; ticket 73 for the rest | Owner's approval of ticket 73 | Low |

**State after PCI-02 and PCI-02A (2026-12-25):** the mitigations of R-01 to R-05, R-10 (notice), R-11 (texts in the report), R-18 and R-19 (method) are in place. R-10 stays open for images
and R-11 for the legal answer. R-06 is lower for AWS rules.
