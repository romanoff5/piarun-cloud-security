# PCI-01 Risk register

`D-` numbers: [architecture](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity). `L-` numbers: [licence assessment](PCI-01-LICENCE-ASSESSMENT.md#open-questions).
Impact and likelihood are judgements: High, Medium, Low.

| ID | Component | Risk | Impact | Likelihood | Mitigation | Prerequisites | Residual |
|---|---|---|---|---|---|---|---|
| R-01 | Provider base, C03 | A failing collector is lost and the scan reports success (D-01) | High | Low | Read every task result and record a gap; test now, fix in PCI-05 or as a separate fix | Owner's go-ahead | Low |
| R-02 | Rules of other providers, C12 | Missing values count as clean (D-02) | High | High | Four outcomes in the new engine; until then treat clean results of these providers as unproven | PCI-04 | Medium until PCI-09 |
| R-03 | `--update` | Gaps disappear (D-04) | High | Medium | Carry gaps over; until then do full scans | Owner's go-ahead | Low |
| R-04 | Results writer, C14 | Truncated results and lost earlier file (D-03) | Medium | Low | Write to a temporary file, check it, then replace | Owner's go-ahead | Low |
| R-05 | Item paths | False changes; an exception can hide another object (D-05, D-06) | High | Medium | Content-based keys; review exceptions on items with a number in the path | PCI-04 | Low |
| R-06 | Regression tests | Tests break with the implementation or repeat its errors | High | High | Contract tests with independent expected results | PCI-02 | Medium |
| R-07 | Independence | Replacement transforms the inherited code instead of being written from sources, by a person or an AI tool | High | High | Independence standard, ledger with exposure, separate sessions for texts, templates and conditions | PCI-03 | Medium: one maintainer |
| R-08 | Independence | Doubts about rights are found after much work is done | High | Medium | Decide L-06 to L-08 before PCI-04, with legal review where doubt remains | Owner | Low |
| R-09 | Local code, P4 | Taken as independent without review | High | Medium | Review for each module; import check | PCI-03 | Medium |
| R-10 | Containers | Missing BSD notice; license combination (L-02, L-04) | Medium | Medium | Restore the notice or replace the files; publish no images | Owner, lawyer | Low |
| R-11 | Delivered HTML reports | Notices not sufficient (L-03) | Medium | Medium | Add the license text to reports; legal answer | Owner, lawyer | Low |
| R-12 | Azure, GCP | Old SDKs, unmaintained packages, accepted advisory until 2027-03-31 | Medium | High | Optional extras; owner's decision before that date | Owner | Medium until PCI-09 |
| R-13 | Four small providers | Work spent on, or removal of, something whose use is unknown | Medium | Medium | Ask users; decide at PCI-10 | Owner | Low |
| R-14 | Programme | Effort is larger than one maintainer can give; two engines stay for long | High | High | Each phase is useful alone; stop point after PCI-08; line counter in CI | - | Medium |
| R-15 | Feature work | New features extend inherited files while they are replaced | Medium | High | New work in the new package after PCI-03; ratchet | PCI-03 | Low |
| R-16 | Migration | Old reports, exceptions or IDs stop working | High | Medium | Schema reader, alias table, old reports as fixtures | PCI-02, PCI-03 | Low |
| R-17 | Provenance measure | Wrong category for a file | Low | Medium | Two methods agree within 3%; uncertain files marked; repeat in PCI-12 | - | Low |
| R-18 | Deferred provider | Diagnostic values kept that evidence rules exclude (D-09) | Medium | Medium | Reported to the owner; decide on a small fix before PCI-09 | Owner's go-ahead | Low |
