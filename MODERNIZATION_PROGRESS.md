# Progress

This log starts with the independent repository `romanoff5/piarun-cloud-security`. The log and release notes of the former fork are not
published, because they described scans of real accounts. The Git history and the specifications in `docs/modernization` remain.
Older documents may still name the former repository, its branch `master`, or commit IDs that no longer exist.

## Azure source-integration readiness audit — BLOCKED before merge (2027-01-02)

- Audited `ticket-50` (`5dd5a4f10b1f902c2996126965556c8092d3dafb`, synced with `origin/main` `6fa6506cf357ffa204bfb4a7b94f0f4eccd877df`) for inactive source integration under `10fe17c068f86aa734cd6cb42aa3940967eb1c23`. **Stopped before merging into `main`**; Azure remains inactive, `ticket 49` remains `needs-triage`, and `ticket-58` (`fc6dce62e`) is untouched.
- Full readiness matrix, 75 classified `PCI-09A.02` dispositions (32 `Incomplete`, 43 `Blocked`, 0 blocking inactive source integration), 23-package dependency/licence inventory, independent review scope and Kubernetes handoff: [.scratch/pci-09a/source-integration-readiness.md](.scratch/pci-09a/source-integration-readiness.md).
- Source-integration blockers: (1) AWS-only wheel/sdist/image exclusion (`pyproject.toml`, `MANIFEST.in`, `docker/Dockerfile-base`, `docker/Dockerfile-aws`, `tests/test_packaging.py` and `tools/verify_distribution.py` ship full trees + `requirements.txt`; ticket 48 owns the split; local `build`/`wheel` absent and Docker daemon not running), (2) unresolved `L-04` licence compatibility (`GPL-2.0-only` vs direct `aiohttp` `Apache-2.0 AND MIT`, `yarl` `Apache-2.0`, 5 transitive `Apache-2.0` packages and `certifi` `MPL-2.0`), (3) unreviewed `main` merges (`7b4552962..5dd5a4f10`) and same-model agent review of `9b8307c67..7b4552962`, and (4) full offline CI not yet run on the final candidate (intentionally deferred while blockers 1–3 prevent merge; historical run `53157543554` covers `eaf8d0bf4`).
- Targeted checks passed on `5dd5a4f10` (Windows, Python 3.14.4, pytest 9.0.3): Run 1 (86 passed, 1 `dateutil` warning) + Run 2 (179 passed, 1 `dateutil` warning; includes all 4 `test_packaging.py` tests, `test_product_identity.py`, `test_pci_boundaries.py`, `test_m09_versioned_reports.py`, `test_pci02a_replay.py`, and Azure CLI/report/tag/compatibility tests), plus quick gates (`architecture_ratchet.py`, `pci_boundaries.py`, `pci_ledger.py`, `pci_inherited_lines.py`).

## Synchronise ticket-50 with origin/main (2027-01-02)

- Merged `origin/main` (`6fa6506cf357ffa204bfb4a7b94f0f4eccd877df`, containing owner strategy commit `10fe17c068f86aa734cd6cb42aa3940967eb1c23`) into `ticket-50` (original local HEAD `b5cdd90666edeedcd3330685e462b319066ced29`, containing remote `eaf8d0bf4fb7f04b4eb6bca009dfc9d867362891`) in merge commit `9a123beeee9ea155b08e91ebe6adfb1feb135025`. Branch-only sync; not merged into `main`, no provider activated, no deployment.
- Conflicts resolved: `.scratch/pci-01r/issues/50-azure-foundation.md` (kept isolated status and reconciled `Blocked by` with the 2027-01-02 decision) and `MODERNIZATION_PROGRESS.md` (preserved all entries from both `ticket-50` and `origin/main`).
- Reconciled active PCI-09A, parent (48-53, 58), programme, roadmap, decision-log and `AGENTS.md` wording to separate inactive source integration from production activation while keeping ticket 49 mandatory for AWS-only acceptance, supported-distribution inclusion and default switch. Preserved historical decisions and CI run `53157543554` on `eaf8d0bf4` as historical evidence.
- Targeted validation (Windows, Python 3.14.4, pytest 9.0.3): conflict-marker scan clean, `git diff --check` exit 0, 0 broken relative links across 22 modified markdown files, `tools/pci_boundaries.py` 0 problems, `tools/architecture_ratchet.py check --base origin/main` (with existing `.cache/ticket-44-check-deps`) 1983 files / 0 problems, `tools/pci_inherited_lines.py compare --base origin/main` 81 changed files / 0 problems, `tools/pci_ledger.py` 1349 governed files / 164 entries, and 10 targeted pytest files/cases passed (86 passed, 1 dateutil warning).
- Source-integration blockers remaining: pre-merge AWS-only wheel/sdist/image exclusion proof for inactive Azure source/SDKs/assets/entry points, licence/dependency review, full offline/cross-provider CI on the integration candidate SHA, and explicit integration review (`ticket 30` part A).
- Production-activation blockers remaining: tickets 46-48, ticket 49 AWS independence gate, installed artifact acceptance (`ticket 28`/`29`/`30` part B), 75 open historical rule dispositions (`ticket 02`), and separate owner switch approval (`ticket 31`).
- Full CI was not executed for this synchronisation assignment (targeted local checks only; commits carry `[skip ci]`).

## PCI-09A: the Azure branch is ready for integration and waits for ticket 49 (2027-01-01)

- Branch `ticket-50` only, pushed at `eaf8d0bf4` on the owner's word, not in `main`. [Ticket 49](.scratch/pci-01r/issues/49-aws-gate.md) needs 48, which needs 46 and 47.
- Before: 36 of the 64 independent rules could be turned on only from Python. After: `--rule-profile FILE` of the opt-in command turns them on. The report keeps
  the file (`azure_details` version 2), and a replay uses it. An object that the file names and the assessment does not have is a gap.
- New: a [permission matrix](docs/azure/PERMISSIONS.md) and a [custom role](docs/azure/piarun-azure-reader-role.json), written from the declared reads and compared
  with them by a test. The [guide](docs/wiki/Azure-Authentication-and-Permissions.md) describes both routes.
- The command asks for a missing client secret without showing it. Sign-in input that cannot be used ends with 101 and no longer with 104.
- `main` at `10e2a9d1c` is merged. Its new import gate found a circle between two Azure collector modules; `CollectorOptions` moved to `catalog.py`.
- No rule, collector read or permission of the baseline changed. AWS, GCP and Kubernetes are untouched. The installed command is unchanged.
- Checks, Windows, Python 3.14.4, pytest 9.0.3: 499 Azure tests and 777 subtests, 282 tests of packaging, provenance, boundaries, ratchet and M07, all quick gates,
  and the [installed prototype](.scratch/pci-09a/issues/28-package-boundaries.md#installed-azure-only-prototype-evidence). The full
  [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53157543554) passed on `eaf8d0bf4`, with 9,798 tests on each of Ubuntu and Windows.
  Nothing was tried against a live tenant.
- Also open for the default switch: 75 of the 81 historical rules have no approved equivalent or retirement ([ticket 02](.scratch/pci-09a/issues/02-coverage-requirements.md)).
- Rollback: revert the commits. A report with a profile cannot be replayed by an earlier version, which refuses it; reports of the baseline can.

## PCI-09A.28 installed Azure prototype (2027-01-01)

- On isolated `ticket-50`, built wheel and sdist prototypes from committed snapshots `266cc9af2` and `7f0c6d064`.
  Verified 138 files in both source/wheel payloads and preserved notices. The pinned Windows Python 3.14.4 clean install,
  upgrade and rollback passed `pip check` and guarded installed smoke. The newer and rolled-back installs each replayed
  both previously written report formats. Targeted independent review passed for the prototype source.
  [Commands, artifact checksums and dependency inventory](.scratch/pci-09a/issues/28-package-boundaries.md#installed-azure-only-prototype-evidence)
- The accepted Azure baseline remains 64 rules, including 36 programmatic activations, with all 81 historical IDs and 22
  declared gaps recorded. No production code, provider dependencies, CLI, default adapter or integration branch changed.
  Historical dispositions and approved profile decisions remain formal acceptance items.
- Final artifact acceptance still needs 48 after 46/47, 49's independent AWS-only proof, the installed compatibility
  matrix and authorized cross-provider CI. The full suite was not run locally. Revert this local tooling/record commit
  to remove the prototype runner. No production installation or integration occurred.

## PCI-09A isolated development closure (2027-01-01)

- The owner accepted the [PCI-09A.29 independent review](.scratch/pci-09a/issues/29-independent-review.md) of
  `ticket-50` at `9b8307c67`. The previous source and behavior verdicts stand. Closure changed the evidence records only.
- An Azure-only offline probe used Windows Python 3.14.4, the repository network/credential guard, and the synthetic
  two-subscription tenant. It verified 64 independent IDs, all 81 historical dispositions, the 28-rule baseline and each
  of the 36 [policy registrations](.scratch/pci-09a/coverage.md#rule-inventory-and-policy-activation). Each of the 22 declared
  unsupported gaps survived assessment, reporting and replay and prevented a clean finding in the affected service.
  A separate guarded command check confirmed 28 baseline rules and rejected a custom ruleset before opening a transport.
- The [integration checklist](.scratch/pci-09a/issues/30-integrate-opt-in.md#integration-checklist) records tickets 28, 48
  and 49 plus the remaining artifact, coverage and CI evidence. The opt-in baseline and legacy default remain available.
  The user-facing policy profile is a proposal. No integration SHA exists and the full suite has not been run locally.
- The existing [PCI-07 viewer work](.scratch/pci-01r/issues/41-viewer-shell.md) is the next shared track toward tickets
  46–49, subject to its own validation and authorization. The next provider phase, [PCI-09B ticket 54](.scratch/pci-01r/issues/54-gcp-foundation.md),
  depends on ticket 49.

## PCI-09A Azure stabilization review (2027-01-01)

- Resumed isolated `ticket-50` at `266cc9af2`. A separate reviewer reproduced a remaining credential-tag filter defect in the
  replacement. Codex fixed the recognized labels and kept ordinary expiry and owner metadata. The reviewer passed five targeted
  repair checks after 77 baseline tests. No other regression was found in the scoped source review.
  [Ticket 29 evidence](.scratch/pci-09a/issues/29-independent-review.md)
- The modern catalogue remains 64 rules with 28 enabled by the opt-in command. All 81 historical IDs are classified. The SQL
  administrator and Blob retention comparisons confirmed distinct behavior without adding an exception alias. The 22 declared
  gap dispositions distinguish unavailable evidence, available APIs outside the approved profile, and missing policy decisions.
  [Coverage](.scratch/pci-09a/coverage.md) · [Collector gaps](.scratch/pci-09a/collector-review.md#declared-gap-dispositions-2027-01-01)
- Targeted offline validation used Windows Python 3.14.4 and pytest 9.0.3. The four comparison, tags and report-integrity files
  and the two package metadata cases ran under the repository guard. Architecture, inherited-line, provenance and import
  boundary gates passed. The full suite and cross-provider CI have not run. Revert the stabilization commit to roll back the
  tag label recognition. This changes neither Azure permissions nor report formats.
- The independent source review is complete. Installed artifact checks need tickets 28 and 48 outputs. Historical decisions,
  approved profile limits, ticket 49 and the prescribed cross-provider CI also remain open. No pushed or integration SHA.

## PCI-09A Azure rules checkpoint (2027-01-01)

- Resumed local `ticket-50` at `e89beee70`. That branch incorporates main through `08b9f66e2`. Local `main` was
  `79a942f9b`, and the verified remote main was `dbf90f2c9`. The Azure planning worktree's untracked archive was preserved.
- The [coverage matrix](.scratch/pci-09a/coverage.md) records 64 independently authored rules, 28 enabled by the opt-in command.
  All [81 historical IDs](.scratch/pci-09a/legacy-rules.md#current-dispositions) have dispositions. One has a verified alias, five have
  approved replacement behavior, 32 are incomplete, 43 are blocked and no historical rule retirement is approved.
- Repaired the remaining recognized credential-tag leak during collection and replay. The [report evidence](.scratch/pci-09a/report-review.md#targeted-follow-up-2027-01-01)
  records 195 targeted offline tests and 449 subtests, compatibility and residual risks. The fix adds no API, permission, report schema or provider changes.
  The architecture ratchet, provenance ledger, inherited-line and import-boundary gates passed. The full suite and CI have not run.
- Ticket 49, installed package proof, independent review, profile and historical dispositions, and cross-provider CI remain open.
  Production integration and push SHAs are absent.

## Main merged into the isolated Azure branch (2026-12-31)

- `main` (`08b9f66e2`) is merged into local `ticket-50`, at the owner's request. Azure is not integrated into `main`: ticket 49 still gates that. Nothing was pushed.
- Git reported two conflicts, in this file and in a ledger entry. The tests found three more, without a conflict in Git: the reader of Azure reports and the reader of exception files use the shared `piarun.contracts.payload` now, because `main` moved a constant and deleted the inherited writer of report files. A test expects an error for the three CIS rulesets that E-91 retired.
- Checks: all Azure test files, the shared tests of schema, ledger, boundaries, preservation and ratchet, and the quick gates. The full suite and the CI have not run. Rollback: revert the merge commit.

## Isolated Azure report verified (2026-12-31)

- PCI-09A.27 adds an opt-in Azure command, tenant report, replay and exception handling in local `ticket-50` commit `d16096d97`. The earlier route stays the default and is unchanged. Each checked item has a path of its own, so an exception accepts one item and schema 1 keeps all evidence. The [report review](.scratch/pci-09a/report-review.md) has the evidence and limits.
- 232 Azure tests and 328 subtests passed, with the shared schema, mapping and report tests. Architecture, provenance, inherited-line and import-boundary checks passed. Commit `f30982f1a` adds the tags that four collectors had left out. A separate session reviewed the work and rejected this ticket because of eight findings, among them that no report could be written for a normal subscription. Commit `784c8c981` repairs them. A second review closed seven and named five new ones, repaired in `a3476ea22`. A third accepted the ticket after one more repair, `9adaed5d9`, with 390 Azure tests and 328 subtests passed. A review by a person is pending. The owner decided about the four rules that answer differently: two stay, and [two Key Vault rules](.scratch/pci-09a/key-vault-rule-requirement.md) flag missing settings since `1c07ff7d0`, written by a separate writer. 411 Azure tests and 481 subtests passed. The [rule for public network access of vaults](.scratch/pci-09a/key-vault-network-rule-requirement.md) uses Microsoft's documented defaults since `69b5c4e25`, accepted by the reviewing session. There is no pushed or integration SHA. Ticket 49 still gates integration.

## Local GCP import restored (2026-12-31)

- `pkg_resources` is available again on the owner's computer with `setuptools 80.9.0`, so the shared schema and mapping contracts pass for all three providers. No dependency, pin, code or gate changed. M11 stays unverified there, because three installed SDKs are older than the pins. See the [environment evidence](.scratch/pci-09a/foundation-environment.md) and the [follow-up for ticket 54](.scratch/pci-09a/gcp-dependency-follow-up.md), which the owner has to move there.

## Isolated Azure bridge verified (2026-12-31)

- PCI-09A.26 joins the isolated Azure collectors and rules with the shared Assessment Engine in local `ticket-50` commit `00c6addad`. The tenant and each subscription have results of their own, with references between services. One earlier rule, storage HTTPS, is shown equivalent and has an alias. Four other candidates answer differently and have none. The [bridge review](.scratch/pci-09a/bridge-review.md) has the evidence and limits.
- 259 guarded tests and 328 subtests passed. Architecture, provenance, inherited-line and import-boundary checks passed. Schema 1 keeps one observation for each resource, which ticket 27 has to settle. Independent review is pending. The GCP `pkg_resources` failure remains. There is no pushed or integration SHA. Ticket 49 still gates integration.

## Isolated Azure rules verified (2026-12-31)

- PCI-09A.20–25 delivered 64 independent Azure rules across 12 services in local `ticket-50` commit `72d0534c224d`. The isolated catalogue includes 28 rules without optional policies. The [rule review](.scratch/pci-09a/rule-review.md) records independent authorship, tests, and remaining coverage gaps. Legacy profiles and exceptions are unchanged.
- The guarded Azure regression passed 121 tests and 258 subtests. Architecture, provenance, inherited-line and import-boundary checks passed. The known GCP `pkg_resources` failure remains a separate environment blocker. There is no pushed or integration SHA. Ticket 49 still gates formal acceptance and production integration.

## Isolated Azure collectors verified (2026-12-31)

- The [isolated review](.scratch/pci-09a/collector-review.md) records 70 stable operation declarations and the independent repair of ARM identity projection, continuation controls and collector traversal. Local `ticket-50` commits are `2250caa9`, `331d03aa` and `cbaa6f14`. Compatibility identifiers and other providers are unchanged.
- The wider guarded Azure suite passed 88 tests and 69 subtests. The pinned Python 3.14.4 Azure suite passed 58 tests and 69 subtests. Provenance, import boundaries, inherited-lines and architecture checks passed. GCP `pkg_resources` remains a separate environment blocker. There is no pushed or integration SHA. Ticket 49 still gates parent acceptance and production integration.

## Azure foundation reaches isolated review (2026-12-30)

- [PCI-09A foundation review](.scratch/pci-09a/foundation-review.md) records the completion of the isolated work in tickets 01–07, for review before any collector work. Local commits `af9e156cf`, `750dcffe9` and `bd1c76f74` deliver the baseline evidence, independent Azure Public credential and collection interfaces, and final transport correction.
- 37 replacement tests and 57 subtests passed in the pinned Azure Python 3.14.4 environment. The default guarded selection passed 67 tests and 57 subtests. The offline Azure browser, provenance and architecture gates passed. The GCP `pkg_resources` blocker reproduces on the unchanged base and remains separate. Broader historical report inputs, live behavior and the full repository gate remain pending. No pushed or integration SHA. Ticket 49 still gates formal parent acceptance and integration.

## Azure foundation starts in isolation (2026-12-30)

- The owner approved [PCI-09A-01](.scratch/pci-09a/authorization.md). Governance amendments are in local `ticket-50` commit `9516ce065`. The [foundation slice](.scratch/pci-09a/foundation-start.md) adds guarded Azure-only characterization for the six legacy credential selections and subscription visibility. It supplies [requirements for a separate author](.scratch/pci-09a/foundation-requirements.md) and records independently authored work to retain. The compatibility adapter and dependency pins are unchanged.
- Python 3.14.4 focused checks passed (22 tests). Provenance ledger, import boundaries, inherited-lines check and architecture ratchet passed. The combined M11 and full schema baselines remain unverified due to the local GCP SDK's missing `pkg_resources`. The local Azure SDK versions differ from the pins. Independent implementation awaits accepted compatibility and SDK prerequisites. No push or integration SHA. Ticket 49 still gates integration and default switch.

## Azure independent workstream plan (2026-12-30)

- [PCI-09A](.scratch/pci-09a/spec.md) records the current Azure provenance, shared Piarun reuse, Microsoft coverage, permissions, historical rule mapping and 32 ordered tickets. The plan is on local branch `docs/azure-parallel-planning`, based on `e8628361d`. Integration and push are outside the assignment.
- Checked the Markdown links and tables, child dependency order, 81 rule IDs and stored profile entries, `git diff --check` and the architecture ratchet with Python 3.14.4 and `mccabe==0.7.0` in an isolated environment. This was documentation validation. Implementation tests, installed wheels and live conditions remain unverified. The [isolation and switch decisions](.scratch/pci-09a/authorization.md) await owner review.
## New finding pages in every report (2027-01-01)

- [Ticket 43](.scratch/pci-01r/issues/43-finding-pages.md#the-pages-are-the-default-2027-01-01), on request of the owner (E-115). All providers. No collector, rule, permission or format of results changes.
- Before: reports have the former finding pages, and the new ones are a preview without files. After: the new pages are the only ones for findings, with CSV and JSON for each finding. The former view has no button and no address any more.
- Display filters and the resource pages of Azure, Google Cloud and the other providers are as before. The former templates stay in the package (ticket 42, step 10).
- The gates that used the former finding pages make the same statements about the new ones. `verify_finding_pages.py` is new in the CI gate `report_frame`.
- Checks: on Windows with Python 3.14.4, the browser gates, the budgets, the quick gates and the targeted tests. Full CI on `d63311a6a` ([run 53212647954](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53212647954)): all gates passed on Linux and Windows except `report_appearance`, because of the 36 images of six views. They are replaced with those of this run; the owner approved them in advance (E-116).
- Rollback: revert the commit. Reports that were already written stay as they are.

## Large reports (2027-01-01)

- [Ticket 46](.scratch/pci-01r/issues/46-large-reports.md#result-of-steps-1-and-2-2027-01-01), steps 1 and 2, integrated into `main` on request of the owner (E-114). Two decisions are open: the limits for SQLite reports and repeated evidence.
- Before: an SQLite report with 6,000 resources did not open from the report server, and a page had all resources of a type at once. After: answers come in parts, the report is decoded once, and lists with more than 100 entries have pages and a search. No collector, rule, permission or format of results changes.
- SQLite reports with more than about 12,600 resources are still refused, by a limit against damaged files.
- New gate `tools/verify_large_pages.py` in `report_frame`. The preview of ticket 43 uses the whole width now.
- Inherited lines: 38,103 as before.
- Checks: on Windows with Python 3.14.4, all browser gates of `report_frame`, `verify_finding_preview.py`, the budgets with three runs, the quick gates and the targeted tests. The full suite and Linux have not run.
- Rollback: revert the commits. Reports that were already written stay as they are.

## All AWS resource pages of `piarun` (2027-01-01)

- [Ticket 42](.scratch/pci-01r/issues/42-resource-renderer.md#result-of-steps-5-to-9), steps 5 to 9, E-106, on the branch `ticket-42-network`. AWS only. All 150 types and two summaries have a declaration. The owner has approved the 17 visible differences (E-111).
- Before: 133 types come from the former templates, and 20 of them show names only. After: all from declarations, with "All fields" and CSV and JSON of `piarun`. No collector, rule, permission or field of the results changes. Azure, Google Cloud and the other providers keep their pages.
- New gate `tools/verify_page_fields.py` in `report_frame`: fields, words, values of a wrong form and hostile texts for 149 types. Two fields of the S3 page that step 4 had left to "All fields" have their lines again.
- Inherited lines: 38,103 as before. The former templates stay (step 10), by decision of the owner of the same day.
- Checks: on Windows with Python 3.14.4, targeted tests, quick gates, `verify_old_pages.py` with 593 addresses, `verify_page_fields.py` with 149 types, `verify_resource_pages.py` with 146 types, `verify_resource_files.py` with 565 addresses, and the budgets for 300, 1,500 and 6,000 resources. The full CI run 53203454004 at `593de83c4` passed on Linux and Windows, with the 24 new reference images that the owner approved (E-112) and with the preview of ticket 43. `main` was fast-forwarded to this commit on 2027-01-01.
- Rollback: revert the commit. Deleting one declaration gives its type the former page again. Reports that were already written stay as they are.

## Finding and evidence preview (2027-01-01)

- [Ticket 43](.scratch/pci-01r/issues/43-finding-pages.md) reached the opt-in checkpoint on `ticket-43`, based on
  `85fd457a7`. A separate clean-room session wrote the finding pages. The comparison and corrected implementation
  were independently reviewed. There are no provider, permission or report schema changes.
- The preview adds lists, detail pages, evidence and status filters while preserving saved identifiers, uncertainty,
  exception associations and the former view and export route. It reuses the public resource interfaces. The full
  resource page provides related context missing from the SQLite summary.
- Targeted Windows validation passed 64 Python and 50 Node checks. Browser checks preserved 54 legacy evidence
  values in both themes, exercised both schemas and formats, and passed the existing browser budgets at 300, 1,500
  and 6,000 resources. Architecture, provenance, inherited-lines and import-boundary gates passed. Inherited-line delta: 0.
- Integrated into `main` at `b1c1cb0af` on 2027-01-01, on request of the owner and with `[skip ci]`. The full CI passed on the
  branch at `cc1c4b5da`, on Linux and Windows. It has not run on the merge. The owner has accepted
  the ticket (E-113). The default switch and its reference images remain pending. The ticket records the rollback and proposed
  shared SQLite context contract.

## Storage and database pages of `piarun` (2027-01-01)

- [Ticket 42](.scratch/pci-01r/issues/42-resource-renderer.md#result-of-step-4), step 4, E-106, on the branch `ticket-42-storage`. AWS only: S3 buckets, DynamoDB tables, and the types of ElastiCache, RDS and Redshift, 13 in all. Integrated at `9f710e366` and published with steps 1 to 3 as a checkpoint, with `[skip ci]` on request of the owner.
- Before: these pages come from the former templates. After: from declarations, with "All fields" and CSV and JSON of `piarun`. No collector, rule, permission or field of the results changes. Azure, Google Cloud and the other providers keep their pages; their reports have two more script files.
- No field that a reader sees today is lost; a program compares them. The owner has approved the twelve visible differences (E-110). They are in the ticket.
- 1,500 resources: RDS and S3 as fast as before, no clear difference for DynamoDB and Redshift, ElastiCache clusters about a fifth slower (5.4 s instead of 4.5 s). No limit was raised.
- **Above 8 MiB for one list, for example about 2,700 buckets, a page from the report server needs minutes.** Results in a file are not concerned. That is for ticket 46.
- Inherited lines: 38,103 as before, because the templates stay until step 10.
- Checks: on Windows with Python 3.14, the targeted tests, the quick gates, `verify_old_pages.py` with 593 addresses, `verify_resource_pages.py` with 17 types, `verify_resource_files.py` with 56 addresses, `verify_report_frame.py`, and the budgets for 300, 1,500 and 6,000 resources, all without a failure. The full suite, Linux and the reference images have not run.
- Rollback: revert the commit. It has its own `tests/data/default-output.json`, so nothing has to be recorded again unless later commits changed it. Deleting one declaration gives its type the former page again. Reports that were already written stay as they are.

## The appearance gate no longer fails by chance (2027-01-01)

- [Ticket 132](.scratch/pci-01r/issues/132-sticky-header-in-reference-images.md), pushed as `ticket-132` and integrated into local `main` at `b0fb77834`. The
  browser sometimes draws the sticky header of the second table of the scan history one pixel too high. The pictures of the gate now have headers
  without `position: sticky`. Tolerance and views are unchanged, and so is the report.
- A first attempt, `97fdcf9a3`, passed on Windows and failed in 16 of 16 runs on GitHub. The second one, `f7653ad86`, changes 3 to 8 pixels
  at round corners in six reference images. The owner approved them on 2027-01-01 (`2eef53547`).
- At `2eef53547` the gate passed in [16 of 16 runs](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53175300672), and the
  [full CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53175296533) passed on both systems.

## A run of the CI by hand checks every commit of a branch (2027-01-01)

- [Ticket 131](.scratch/pci-01r/issues/131-base-of-a-run-by-hand.md), correction of PCI-03, CI only. Before, the ratchets of a run by hand compared with the parent commit. After, with the commit
  where the branch left `main`. A run of `main` by hand still compares with the parent, and now says so. No change of the product, of a provider or of a permission.
- Implemented in `3d8757700`, pushed as `ticket-131`. [Full CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53172467015) passed there on Linux and Windows, 9,321 tests each. Integrated into local `main` at `552edc3a9`.

## Independent report exports and history (2027-01-01)

- [Ticket 45](.scratch/pci-01r/issues/45-exports-history.md) integrated into local `main` at `ad0ad8354`, after ticket 44. Export and
  comparison run from `piarun` using the saved-data contract. SARIF, OCSF, CSV, JSON Lines, and the original CLI
  entry point preserve fingerprints, exception associations and schema 0/1 behavior. No provider permissions change.
- `scout-report history RESULTS --output previous.json` opens SQLite history through the existing offline picker.
  The scan history keeps recorded exceptions out of the resolved count. Native SQLite import and shared viewer
  work await coordination. The renderer and shell interfaces remain as in ticket 42.
- Windows validation passed 100 targeted Python tests with Python 3.14.4, pytest 9.0.3 and SQLite 3.50.4, plus
  three Node history tests. The original implementation matched all four synthetic exports byte for byte and all
  nine comparisons. Independent review passed.
- The previous AWS coverage lookup is available with `PIARUN_LEGACY_REPORT_EXPORTS=1`. Reverting the ticket
  also restores the former report-tool layout. Ticket 47's readiness notes record its remaining prerequisites.
- [The first full CI run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53154408787) at `7bad5e642`
  found an integration test in the contract harness and a stale asset digest. The test moved out of the contract
  directory. The only golden update reflects the two packaged copies of the scan history script on `10e2a9d1c`.
- The [full CI rerun](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53158115606) passed at
  `c1ec31bff` on main base `10e2a9d1c`, with 9,319 tests per operating system, the browser checks and both SQLite HTTP gates.
- Ticket 47's direct dependencies are complete. PCI-07 acceptance still depends on tickets 42, 43 and 46.

## Independent SQLite report server (2027-01-01)

- [Ticket 44](.scratch/pci-01r/issues/44-report-server.md) integrated into local `main` at `bc1eb1e77` from `origin/main` at `10e2a9d1c`.
  The SQLite viewer uses the standard-library loopback server and the ticket 40 decoder. Existing reports, routes and permissions stay compatible.
- Host and Origin checks protect saved assessment data from cross-site requests. Read-only SQLite, a file allowlist and an 8 MiB cap
  constrain report access. `PIARUN_LEGACY_REPORT_SERVER=1` selects the previous server for rollback.
- Targeted Windows checks with Python 3.14.4 and pytest 9.0.3 covered the native HTTP gate, legacy WSGI, versioned reports and historical decoding.
  The broader legacy selection hit the machine's symlink privilege and Windows' 32,767-character environment-variable limit
  for two pytest case IDs.
- The standalone server command opens a saved SQLite report without initializing a provider. Independent review confirmed the field bounds,
  archived WAL and rollback-mode handling, and the request queue.
- Ticket 42 overlaps in viewer and CI scheduler files. Ticket 44 kept the browser helper's interface, registered the Windows gate in the workflow
  and left viewer and scheduler files untouched. [Full CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53154404399)
  passed on Linux and Windows at `fc3a1e145`, based on `3938b3289`. The [rerun](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53157564734)
  passed at `bc1eb1e77` on main base `10e2a9d1c`, with 9,313 tests per operating system, the browser checks and both SQLite HTTP gates.

## CSV and JSON of the first four resource pages (2027-01-01)

- [Ticket 42](.scratch/pci-01r/issues/42-resource-renderer.md#result-of-step-3), step 3, decision G of E-106, on the branch `ticket-42-files`. AWS only: SQS queues, SNS topics, EBS snapshots, RDS subnet groups. In `main`.
- Before: the former scripts made the files of every page. After: `piarun` makes those of a type with a declaration. Rows, columns and values are the same; a program compares them.
- If a part does not arrive from the report server, there is no file, and the message names the part.
- The owner approved two differences (E-109), each in its own commit: the file name says the type and the Region, and each resource has its Region and VPC.
- A list above 8 MiB is slow from the report server. That is for ticket 46.
- Checks: the targeted tests and the quick gates on Windows with Python 3.14, among them the new `verify_resource_files.py`, which the gate `report_frame` starts. The full suite has not run.
- Rollback: revert the commits, the last one first.

## The first four resource pages of `piarun` (2027-01-01)

- [Ticket 42](.scratch/pci-01r/issues/42-resource-renderer.md#result-of-step-2), step 2, E-106, on the branch `ticket-42-renderer`. AWS only: SQS queues, SNS topics, EBS snapshots, RDS subnet groups. In `main`.
- Before: every resource page comes from the former templates. After: a type with a declaration is drawn by `piarun`, all others as before. No collector, rule, permission or field of the results changes.
- No field that a reader sees today is lost; a program compares them. The section "All fields" shows the rest. A value that could not be read says "Not read" and no longer looks empty, "False" or "0".
- The owner has approved the twelve visible differences (E-108). They are in the ticket.
- 1,500 resources are drawn as fast as before. A report has seven more files and waits for the disk as often as before.
- Checks: the targeted tests and the quick gates on Windows with Python 3.14, among them `verify_old_pages.py` with 593 addresses and the new `verify_resource_pages.py`, which the gate `report_frame` starts. The full suite has not run.
- Rollback: revert the commit. Deleting one declaration gives its type the former page again. Reports that were already written stay as they are.

## Synthetic reports for every page of an AWS resource type (2027-01-01)

- [Ticket 42](.scratch/pci-01r/issues/42-resource-renderer.md), step 1, E-106, on the branch `ticket-42-plan`. Tests only; no scan and no report changes.
- A generated account and two more reports have content for 147 of the 150 types. Before, the synthetic reports of the comparison had 55.
- A list says for each of the 147 pages which fields of a resource a reader sees. Of 4,731 fields on 127 pages, 2,885 are on no page and only in the results file. 20 more pages have no details at all.
- The other three are empty in every scan: Direct Connect, ECR images, EFS. The reasons are in the ticket, and the owner decides about them. EventBridge and MSK were empty too, and are repaired (X-128).
- Checks: the targeted tests and the quick gates on Windows. The full suite has not run.
- Rollback: revert the commits.

## EventBridge and MSK are read (2027-01-01)

- [Ticket 130](.scratch/pci-01r/issues/130-eventbridge-and-msk-are-read.md), X-128, E-107, AWS only. Before, both services stopped in every scan, because the SDK has other names for them. The report said "failed".
- Scans now use permissions that the documented policy already had. A role with a smaller policy gets gaps for them.
- Checks on Windows with Python 3.14 and botocore 1.43.123: the targeted tests and the quick gates. The full suite has not run.
- Rollback: revert the commit.

## Writing a report no longer waits for the disk 34 times (2027-01-01)

- After step 8 of [ticket 41](.scratch/pci-01r/issues/41-viewer-shell.md) the Windows CI took 683 to 800 s for its gates, before 401 to 494 s. Run 53119943672 failed: writing a report of 300 resources took 4.6 s of 2.
- **Cause:** each new file of a report waited until the disk had it (`os.fsync`). The new frame has 31 files that are copied from the package, so a scan waited 34 times and not 3 times. Affected: the reports of all providers.
- **Now** only the results, the exceptions and the page wait, 3 times with either frame. Content and look of the report are the same. After a power failure a copied file may be empty until the next report is written; that was already so for the older copied files.
- **Measured** on one hosted Windows computer, run 53135443697, 300 resources, four processes at once, median of seven scans in each process:

  | | Waits | Write, s | Whole scan, s |
  |---|---:|---:|---:|
  | Old frame | 3 | 0.20-0.33 | 1.3-1.5 |
  | New frame, before | 34 | 1.97-2.01 | 3.0 |
  | New frame, before, with the waits switched off | 0 | 0.21-0.26 | 1.3-1.4 |
  | New frame, after | 3 | 0.28-0.34 | 1.4-1.5 |

  `tests/contract/test_failures.py` in four processes on one such computer, in turn: 99 and 104 s before, 81 and 71 s after. On Linux writing takes 0.17-0.18 s before and 0.16-0.17 s after. Real-time virus scanning is off on the hosted Windows computers, so it is not a cause.
- Full CI run 53134818333 on `a39033ad0` passes on Linux and Windows. The Windows gates took 559 s. Test files without a report need as long as before ticket 41, so the waits had slowed down other work too.
- **Still slower than before ticket 41** by 65 s or more. A scan itself is not. The probable reason is the gate `report_frame`, which runs for about 200 s beside the tests; this was not measured separately, and the gate stays as it is.
- Two tests count the waits, so a slow or fast computer does not change their result. Both fail without the repair. No limit, test or gate was weakened.
- Checks on this computer, Python 3.14: tests of the page, the bridge, the data files, writing and the default output, flake8 on the changed files, ratchet, boundaries and ledger.
- Rollback: revert the commit.

## Every scan writes the report with the new frame (2027-01-01)

- Step 8 of [ticket 41](.scratch/pci-01r/issues/41-viewer-shell.md), E-104, for all providers. Pages of resources and findings are still the former ones, through the bridge of ticket 128.
- **What a reader sees differently** is in the ticket, section "Differences for the owner's approval". Results, addresses and names of files are the same, and earlier reports are not changed.
- Checks, Python 3.14 and Chrome 159 on Windows: all browser gates with the switch on, and the test files that read a report. Three tests fail on this computer with and without the change: two with long names and one that needs the right to make links. The rest ran in the CI.
- On `main` as `395cf4857`. CI run 53113639121 passes on this commit on Linux and Windows: full suite, package and 102 reference images, six of them new (E-105). A report with 6,000 resources opens in 1.1 seconds on Linux, before in 14.6.
- The next run of the same commit, 53114313569, failed on Linux: with reduced motion, numbers of the dashboard had the wrong colour for a moment on a slow computer. Repaired in `components.css`, with a check that slows the processor; details are in the ticket.
- The run of `680c68497`, 53115396547, failed on Linux in two other places. The speed test of the collection needed 25.77 s of 25 on a busy computer; it now measures again, at most three times, with the same limit.
  One reference image (history, dark, 390 px) differed in the header of a table. The cause is not known, no image and no gate was changed, and the next run shows whether it comes back.
- The run of `35e737177`, 53117390680: Linux passes with all 102 images, so the difference did not come back. Windows failed in the test that the time budget notices a slow scanner.
  It compared two measurements, and the one without the slowdown had been slow too. Now the deliberate pause takes the whole limit.
- The old frame stays in the repository until the owner agrees to its removal, [ticket 129](.scratch/pci-01r/issues/129-remove-old-frame.md).
- Rollback: revert the commit, or set `NEW_FRAME` in `ScoutSuite/bridge/report_page.py` to `False`.

## The old pages of the report work in the new frame (2027-01-01)

- [Ticket 128](.scratch/pci-01r/issues/128-bridge-for-old-pages.md), step 7 of ticket 41, E-104. Pages of resources and findings keep their code and get the address, title, menus and dialogs from the new frame. **No scan uses it yet:** step 8 sets `NEW_FRAME` in `ScoutSuite/bridge/report_page.py`.
- **Affected:** the report of all providers. No collector, rule, permission or result changed. In today's report only the filter of findings lists changed: it still works after another page.
- **Repaired on the way, in the new frame:** addresses of one Region that are opened directly, subnets after VPCs, and files saved from the report server, which could be 69 MB instead of 13 KB.
- Checks, Python 3.14 and Chrome on Windows: the new gate `tools/verify_old_pages.py` (593 addresses, 80 seconds), the browser gates with either frame, budgets, report server, targeted tests, ledger, boundaries, inherited lines and ratchet. One local test fails as before, because Windows does not let this account make a symbolic link. The full suite, Linux, the reference images and the packages run in the CI after a push.
- Rollback: revert the commit.

## The frame of the report has an independent implementation (2027-01-01)

- Steps 4 to 6 of [ticket 41](.scratch/pci-01r/issues/41-viewer-shell.md), E-104: sidebar, header, dashboard, themes, menus, dialogs, saved files, history. **No scan uses it yet.** The old pages come with [ticket 128](.scratch/pci-01r/issues/128-bridge-for-old-pages.md), the switch in step 8.
- No jQuery, Handlebars or Bootstrap. One function makes each element and sets only text, so a value of a scan cannot become markup or run. A test refuses every other way.
- A service counts as passed only if the scanner says so and nothing is missing. The ticket lists this and the other small differences from today, for the owner's approval before the switch.
- Checks, Python 3.14, Node and Chrome 159 on Windows: the new gate `tools/verify_report_frame.py` with nine planted faults, design and end-to-end checks of today's report, tests of the page and of the scripts, ledger, boundaries, inherited lines (38,112, unchanged) and ratchet. The full suite, Linux and the packages run in the CI after a push.
- Rollback: revert the commit.

## The page of a report has an independent writer (2027-01-01)

- Step 3 of [ticket 41](.scratch/pci-01r/issues/41-viewer-shell.md), E-104. `piarun/report/page.py` writes `NAME.html` and the folder `inc-piarun` with the files of the viewer: all of them or none. **No scan uses it yet**, and the page is still empty; the frame follows in steps 4 to 7, the switch in step 8.
- The page has no value of the scan in it, only the names of the data files. So a hostile name of a resource cannot become markup there. A name of a report with special characters leads to its own files.
- Checks, Python 3.14 on Windows: the tests of the page, 8 planted failures with and without an earlier report; the files of a scan; ledger, boundaries, inherited lines (38,116, unchanged) and ratchet. The built package is checked in the CI.
- Rollback: revert the commit.

## The report checks look for what a reader sees (2027-01-01)

- Step 1 of [ticket 41](.scratch/pci-01r/issues/41-viewer-shell.md), E-104. The plan for the new frame of the report is approved.
- **Before:** the browser checks found the frame by ids and classes of today's page. **After:** by role, name and text, from one place, `tools/report_frame.py`. So they can judge a new frame without old names in it. Nothing in the report changed, and no expectation is weaker: the colours of theme and status are now measured on the screen and not read from the name of a file or class.
- Checks, Python 3.14 and Chrome 159 on Windows: design, end to end, budgets for 300 resources, the P5 pipeline. 68 photographs (17 views, both themes, 1440 and 390 pixels) are the same byte for byte with the former and the new way to open a view. The planted changes are found. The 102 reference images need the fixed browser on Linux, so the CI has to show them.
- The P5 pipeline check ends with an error on Windows, before this change too: a database is still open when its folder is deleted. With that error ignored it passes.

## Our own styles and scripts of the report are in `piarun` (2027-01-01)

- [Ticket 127](.scratch/pci-01r/issues/127-own-viewer-files.md), step 2 of ticket 41 (E-104). Own files moved, not written again. `report_sanitizer.js` stays with the old pages. The ticket has the result for each file.
- A report looks and behaves as before. It has five more files, because two were split. `ScoutSuite/bridge/viewer_files.py` puts them where the page looks for them.
- Inherited lines: 38,112, 4 less. Three of them are **no replaced code**, but closing brackets in `modal.css`, which Git does not follow to the new folder. The fourth is an empty tag for the author, which is gone from the page.
- Checks, Python 3.14 on Windows: see the ticket. The full suite, the 102 reference images and the packages run in the CI.
- Rollback: revert the commit.

## Architecture ratchet for JavaScript (2027-01-01)

- Second half of [ticket 73](.scratch/pci-01r/issues/73-ratchet-javascript.md), E-103. Functions and classes in JavaScript have the limits of AGENTS.md now, measured with `tree-sitter` (MIT, a test tool only). The next step is the new viewer, ticket 41.
- 45 violations of today's scripts are in the baseline. They can only go down. A new language brings in only what the commit before it had, so no worse code comes in with it.
- Not measured: TypeScript, and scripts inside HTML files.
- Checks, Python 3.14 on Windows: the tests of the ratchet; all 273 functions have the same lines, parameters and complexity with the parser of Node. The full suite runs in the CI, which installs the two packages for the first time.
- Rollback: revert the commit.

## Import gate: no circles and no hidden imports (2026-12-31)

- First half of [ticket 73](.scratch/pci-01r/issues/73-ratchet-javascript.md). `tools/pci_boundaries.py` fails if modules of `piarun` import each other, also inside functions, and for loaders under another name. The metrics for JavaScript are the section above.
- One circle was there. The functions that `coverage_reconciliation.py` and `coverage_reconciliation_deep.py` share are in `coverage_sources.py` now. Own code, moved without a change; no finding changes.
- Checks, Python 3.14 on Windows: 27 tests of the gate, 7 of them failed before; the test files of the two modules. The full suite runs in the CI.
- Rollback: revert the commit.

## An event is watched only if an alarm follows its filter (2026-12-31)

- X-85 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 113](.scratch/pci-01r/issues/113-alarms-for-metric-filters.md), E-102.
- **Before:** the 14 rules `logs-no-alarm-*` looked at the text of metric filters. A filter without an alarm counted as watched, and a Region without a filter was silent. **After:** each event is judged once for the account: trail, log group, filter, alarm, action. The report names the first missing link, and says unknown for what it cannot see.
- New field `cloudwatch.watched_events`, new page for it. The items of the 14 rules are new, so **exceptions saved for them have to be made again**. No new permission. Only the ruleset `detailed` uses these rules.
- X-01 is a mandatory acceptance requirement of PCI-09B now, see [ticket 57](.scratch/pci-01r/issues/57-gcp-rules.md). No Google Cloud code changed.
- One independent review of all four slices. It found an alarm for one value of a dimension that counted as enough, a read-only trail that was unknown and not missing, and a limit of X-46 that was not named. All are repaired or named; what it found from before is X-127.
- Checks, Python 3.14 on Windows: 40 cases for the chain, the cases of the 14 rules in four accounts, the page rendered with the bundled Handlebars. The first full run in the CI (`f8f26c334`, run 53057054718) failed on both systems with one test: the 14 rules have a proof now, so their findings claim an observed configuration, and the record of claims still had the former counts. The record is corrected in a commit of its own; everything else passed.
- Rollback: revert the commit.

## `Allow` with `NotPrincipal` is unknown everywhere (2026-12-31)

- X-100 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 112](.scratch/pci-01r/issues/112-allow-with-notprincipal.md), E-102. AWS does not support this form and names no effect.
- **Before:** secrets, streams, event buses, MSK clusters, REST APIs and OpenSearch domains with it counted as open to everyone, while the rules of S3, SQS, SNS, SES and IAM said that it cannot be decided. **After:** all say that it is unknown, and the finding is incomplete. An open statement beside it is still public.
- Checks, Python 3.14 on Windows: 23 new cases, 19 of them failed before; the test files of the six services; no recorded finding differs apart from one rule text. The full suite runs in the CI.
- Rollback: revert the commit.

## IAM: alternative statements, permissions boundaries and FIDO devices (2026-12-31)

- X-46, X-47 and X-49 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 126](.scratch/pci-01r/issues/126-iam-statements-boundaries-mfa.md), E-102. The first of three slices before the AWS gate.
- **Before:** the page of permissions could show MFA as required although another statement allows the same without it; an identity with a policy as its permissions boundary could seem to have the permissions of the policy; a FIDO security key counted as a virtual device. **After:** all three say what AWS documents.
- New fields: `conditions` (only if statements differ), `boundary_only` in `attached_to`, `mfa_device_types`. No new permission; one more request for a policy that is both attached and a boundary.
- Checks, Python 3.14 on Windows: the test files of IAM, of buckets and of CIS evidence; the changed pages rendered with the bundled Handlebars; no finding differs in 1,386 recorded ones. The full suite runs in the CI.
- Rollback: revert the commit.

## The errors file belongs to the results beside it (2026-12-31)

- X-120 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 125](.scratch/pci-01r/issues/125-errors-of-earlier-scans.md), E-101. All providers.
- **Before:** a scan without errors left `scoutsuite_errors_NAME.json` of an earlier scan with the same name. **After:** the file is an empty list then. Without an earlier file there is still none, and no file is deleted.
- `--update` keeps the errors of services that it did not read again, also if it has new ones, which replaced them before. `--local` keeps all errors.
- No finding, gap or exit code changes. Nothing in the product reads this file as data, except the two options above.
- Inherited lines: 38,132, two fewer.
- Checks, Python 3.14 on Windows: `tests/test_errors_of_earlier_scans.py` (9 cases); all recorded scans of the three providers give the same files as before; 175 tests of the ten test files about reports and saved results. The CI has passed on Linux and Windows (`6b03e4413`, run 53044755745).
- The CI has passed on Linux and Windows for tickets 122 to 124 (`2e5584ef7`, run 53039953935).
- Limits: an error that names no service stays after `--update`, because nobody knows what it belongs to. Rollback: revert the commit.

## Five more texts about open groups claim only what the rule sees (2026-12-31)

- X-125 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 124](.scratch/pci-01r/issues/124-open-group-texts.md), E-100: the rules for DB security groups, Redshift cluster security groups, ICMP, port ranges and other open ports.
- **Before:** the texts said that strangers can reach the resources behind an open group. **After:** they say that the group is open, and that the use of the group and the other settings on the way are not checked.
- Two more sentences of advice: AWS Batch, AWS Glue and Amazon ECS can keep the ID of an unused group, and an open connection can outlast a changed rule.
- Titles, IDs, levels, conditions and proofs are the same. A separate writer wrote the texts from a [requirement](.scratch/pci-06/open-group-texts-requirement.md), with [notes](.scratch/pci-06/open-group-texts-notes.md).
- Checks: in the recorded findings and result files only texts and references of these seven rules differ; the comparison of the rules (3,990 approved differences, 0 problems); no copied text; the whole test suite in six processes (8,976 of 8,977 tests pass; the other one is about symbolic links and cannot run on this laptop). The CI has not run. Rollback: revert the commit.

## The text about an open port in a used group claims only what the rule sees (2026-12-31)

- X-124 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 123](.scratch/pci-01r/issues/123-port-in-use-text.md), E-99. Rule `ec2-security-group-opens-known-port-to-all-in-use`, only in the ruleset `detailed`.
- **Before:** the rationale said that the port "can be reached from every address". **After:** the group lets every address in and something uses the group; this is no confirmed exposure, because a public address, a route, a network ACL and a listening service are not checked. The remediation is new, and there are five references of AWS.
- Title, level, condition, proof and ID are the same. A separate writer wrote the text from a [requirement](.scratch/pci-06/port-in-use-text-requirement.md), with [notes](.scratch/pci-06/port-in-use-text-notes.md).
- **Found, not repaired:** X-125, five more texts about open groups that go further than their rules.
- Checks: in the recorded findings only the text of this rule differs; the comparison of the rules (3,990 approved differences, 0 problems); no copied text; the whole test suite again, with the same result as for ticket 122. The CI has not run. Rollback: revert the commit.

## A security group is called unused only if every possible user was read (2026-12-31)

- X-123 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 122](.scratch/pci-01r/issues/122-unused-groups-in-partial-scans.md), E-99.
- **Before:** a scan of EC2 without EMR, CodeBuild and Lambda called a group without a known user unused, with a complete proof. **After:** the group is unknown, the finding is incomplete, and it names the services that are missing. Someone could have deleted a group that a function or a build needs.
- **For users:** `ec2-unused-security-group` needs a scan with `ec2`, `emr`, `codebuild` and `awslambda`. A scan of all services finds the same groups as before. No new request to AWS and no new permission.
- The synthetic network account of the contract scans these services now, too, because its unused group could not be found any more.
- Checks, Python 3.14 on Windows: `tests/test_unused_groups_in_partial_scans.py` (7 cases, one for each service left out, all of them, a full scan, default groups, a Region without the services; the 4 cases with a service left out fail before the change); 1,386 recorded findings and 463 result files of synthetic accounts, compared before and after with everything read: no difference; the whole test suite in four processes (8,976 of 8,977 tests pass; the other one is about symbolic links and cannot run on this laptop). The CI has not run.
- Limits: no live account was scanned, and the page of the report was not opened in a browser. Rollback: revert the commit.

## An open port in a group whose use is not known (2026-12-31)

- X-122 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 121](.scratch/pci-01r/issues/121-open-ports-and-unknown-use.md), E-98. Only the ruleset `detailed` has the two rules, for SSH.
- **Before:** if AWS had refused a list of possible users, a group with SSH open to everyone was reported as unused, level "warning", and the rule for groups in use, level "danger", called it secure. Both proofs were complete. **After:** the port is still reported, but both findings are incomplete and name the service that was not read.
- The rule for unused groups has a new title, "... in a Security Group Without a Known Use", and new advice: first look for a user of the group, then remove the rule. The ID of the rule is the same.
- New in the results: `open_group_use` of a security group. No new request to AWS and no new permission. A separate writer changed the rules from a [requirement](.scratch/pci-06/open-group-use-requirement.md), with [notes](.scratch/pci-06/open-group-use-notes.md).
- `default_group_use` says `unknown` and no longer `not_applicable` for a group whose name was not read. No finding depended on it.
- **Found, not repaired:** X-124, a text that claims too much, for the owner. X-123 is open, too.
- Inherited lines: 38,134, no change.
- Checks, Python 3.14 on Windows: `tests/test_open_group_usage.py` (15 cases; the 7 scans in which something was not read fail with the rules of before); recorded output compared before it was written anew: in whole scans no finding, number or status differs, only the new field and the new texts, and the recorded requests are the same; the comparison of the rules (3,990 approved differences, 0 problems); the whole test suite in four processes (8,969 of 8,970 tests pass; the other one is about symbolic links and cannot run on this laptop). The CI has not run.
- Limits: no live account was scanned, and the page of the report was not opened in a browser. Rollback: revert the commit.

## A default security group is not called secure if its users were not all read (2026-12-31)

- X-121 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 120](.scratch/pci-01r/issues/120-use-of-default-groups.md), E-97.
- **Before:** `ec2-default-security-group-in-use` called a default group with its initial rules secure if it had no known user, also if AWS had refused a list of possible users. **After:** such a group is unknown, the finding is incomplete, and it names the service that was not read. A group with a known user stays a finding.
- This holds for network interfaces, Lambda functions, CodeBuild projects and EMR clusters, for each Region on its own. A service that was not selected counts as not read. **A scan of EC2 without these services says "incomplete" here now.**
- New in the results: `default_group_use` of a security group. No new request to AWS and no new permission. A separate writer changed the proof of the rule from a [requirement](.scratch/pci-06/default-group-use-requirement.md), with [notes](.scratch/pci-06/default-group-use-notes.md).
- **Found, not repaired:** X-122 and X-123, for the owner.
- Inherited lines: 38,134, no change.
- Checks, Python 3.14 on Windows: `tests/test_default_group_usage.py` (20 cases; the 13 scans in which something was not read fail with the code of before); recorded output compared before it was written anew: in scans only the new field differs, and the recorded requests are the same; the comparison of the rules (3,968 approved differences, 0 problems); the whole test suite in four processes (8,953 of 8,954 tests pass; the other one is about symbolic links and cannot run on this laptop). The CI has not run.
- Limits: no live account was scanned, and the page of the report was not opened in a browser. Rollback: revert the commit.

## Nothing to check is not a review (2026-12-31)

- X-103 again, [ticket 118](.scratch/pci-01r/issues/118-acm-ses-and-review-status.md), E-96. The first repair (E-94, below) went further than the owner wants.
- **Before:** a rule of level "review" that had nothing to check had the status `review`. **After:** `not_applicable`, as before that repair. A finding that a person decides still has `review`, and missing data `incomplete`.
- Rules that depend on a policy are not touched: they always had `review` there.
- Checks, Python 3.14 on Windows: new cases in `tests/test_policy_review_severity.py` for the three states, for both kinds of rules; recorded output compared before it was written anew: 17 values differ, all from `review` to `not_applicable`; the comparison of the rules (3,965 approved differences, 0 problems); the whole test suite in four processes (8,933 of 8,934 tests pass; the other one is about symbolic links and cannot run on this laptop). The CI has not run.
- Limits: no live account was scanned. Rollback: revert the commit.

## A security group can have any name (2026-12-31)

- X-119 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 119](.scratch/pci-01r/issues/119-group-names.md), E-95.
- **Before:** if one security group was called `unknown`, `failed`, `denied`, `partial`, `unavailable` or `n/a`, the findings of `ec2-unused-security-group` and `ec2-default-security-group-in-use` were incomplete, for all groups. **After:** these are names like any other. A group whose name was really not read is still incomplete. The same groups are reported as before.
- The proof of a rule has a new type `text`, for text that a customer chose ([description](docs/modernization/RULE_EVIDENCE.md)). A separate writer changed the two rules from a [requirement](.scratch/pci-06/group-name-requirement.md), with [notes](.scratch/pci-06/group-name-notes.md).
- No other rule has this fault. It was measured by replacing such texts in seven synthetic accounts and in made-up data for all AWS rules with a proof; the ticket has the numbers and the limits.
- **Found, not repaired:** X-121, for the owner. A default security group can be called secure although a possible user of it was not read.
- Inherited lines: 38,134, no change.
- Checks, Python 3.14 on Windows: `tests/test_group_names.py` (44 cases, 16 fail with the code of before); the comparison of the rules (3,966 approved differences, 0 problems); the whole test suite in four processes (8,931 of 8,932 tests pass; the other one is about symbolic links and cannot run on this laptop). No recorded output changed. The CI has not run.
- Limits: no live account was scanned. Rollback: revert the commit.

## Own code writes and reads the files of a report (2026-12-31)

- [Ticket 40](.scratch/pci-01r/issues/40-results-writer.md) of phase PCI-07, approved for this ticket only. Commits: "Independent code writes and reads the files of a report" and "Every scan writes and reads its files with piarun".
- **Before:** inherited code wrote the results, exceptions and errors, one after the other. **After:** `piarun` writes them, all or none. The files are byte for byte the same, for AWS, Azure and Google Cloud, in both formats. The present viewer, the report server and earlier reports of schema 0 and 1 work without a change.
- **Stricter:** results that have no status, or that claim to be complete and list a gap, are not written (exit code 109). An object of an SDK that shows no fields was `{}` without a word; now its service has the gap `UnreadableValue`. Which fields of a provider get into a report is a named list, and a test fails for a field that is in no list.
- SQLite values from before 2026-12-24 are read by an own small reader that knows only data. Python's reader for this format is not used there any more.
- Inherited lines: 38,185 before, 38,169 after; PCI-07 5,946 and 5,938.
- Checks, Python 3.14 on Windows: four new files of contract tests and `tests/test_bridge_report_files.py`; 19 scans compared with the code of before; the browser, SQLite server, pipeline and budget gates; the whole test suite in eight processes (8,881 of 8,887 tests pass). Of the other six, none passes on `main` on this laptop either: one needs the right to make symbolic links, two have a name that is too long for Windows, and three need newer SDKs of Azure and Google Cloud than are installed here. The ledger, boundary, inherited line and architecture gates pass.
- Limits: no live account was scanned. The appearance gate and the headless check of hostile content need Linux and have not run; the sample report of the first is byte for byte that of before. The CI has not run. Found: X-120, open, low.
- **The former writer is deleted** (owner, 2026-12-31), in a commit of its own; nothing used it any more. Its tests now test the new writer. The whole suite ran again, with the same six failures (8,882 of 8,888 tests pass). Inherited lines: 38,134; PCI-07 5,903.
- Rollback: revert the commit of the deletion, and then the second commit.

## Two rules of ACM and SES, and the status "review" (2026-12-31)

- X-89, X-91 and X-103 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 118](.scratch/pci-01r/issues/118-acm-ses-and-review-status.md), E-94.
- **Certificates with an opt-out from public logs (X-89). Before:** level "warning", with the advice to change a setting that nobody can change any more. **After:** level "review", with the advice to look for the certificate in the public logs. The same certificates are found.
- **SES identities whose DKIM is not verified (X-91). Before:** an e-mail address was reported, too. **After:** only domains, because AWS gives the status only for them. An identity has the new field `IdentityType`, and the report shows it. No new request, no new permission.
- **Found by the test for X-91:** a domain with the status `Failed` was reported as incomplete, because the proof took this word of AWS for a value that could not be read. Repaired. Two EC2 rules can have this with a security group of such a name: X-119, open, low.
- **Findings that a person decides (X-103). Before:** only rules that depend on a policy had `assessment_status: review`. **After:** every finding of level "review" has it, unless data was missing. A program that reads the status sees more findings with `review`.
- A separate writer changed the two rules from a [requirement](.scratch/pci-06/acm-ses-requirement.md), with [notes](.scratch/pci-06/acm-ses-notes.md).
- Inherited lines: 38,185, no change.
- Checks, Python 3.14 on Windows: `tests/test_ses_domains.py` (40 cases) and new cases in `tests/test_policy_review_severity.py`, three of which fail with the code of before; the page of the identities in a browser, with a made-up account; the comparison of the rules (3,964 approved differences, 0 problems); the whole test suite in four processes (8,548 of 8,579 tests pass at once). 29 compare recorded output, and one the list of the rules. Their old and new content was compared: outside of the two rules only `assessment_status` differs, 78 times, and it is always `review` now. They are recorded anew and pass. One is about symbolic links and cannot run on this laptop, the same before. The ledger, boundary, inherited line, rule text and architecture gates pass.
- Limits: no live account was scanned. Not checked: the status that SES gives for a domain with an own key. Rollback: revert the commit.

## Three places where the AWS report showed something wrong (2026-12-31)

- X-87, X-88 and X-117 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 117](.scratch/pci-01r/issues/117-three-display-repairs.md), E-92. **No finding of our rulesets changes.**
- **Security groups that admit a public network (X-87). Before:** the display filter also listed private networks such as `172.20.0.0/16`. **After:** it knows the three whole ranges of RFC 1918.
- **Roles that Amazon EC2 or AWS Lambda can use (X-88). Before:** a role whose trust policy names several services was missing in the list. **After:** it is there, and `ec2.amazonaws.com.cn` counts as Amazon EC2.
- **An account without a password policy (X-117). Before:** the results had the length `1`, and the report said that one character is enough. **After:** the length is `8`, and the report explains the default of AWS. A ruleset of a user with a minimum of 8 or less does not report such an account any more.
- A separate writer changed the two filters from a [requirement](.scratch/pci-06/display-filters-requirement.md), with [notes](.scratch/pci-06/display-filters-notes.md).
- Inherited lines: PCI-07 5,949 before, 5,946 after; all phases 38,188 and 38,185.
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_display_filters.py` (31 cases, eight fail with the filters of before); the page in a browser, with a made-up account; the comparison of the rules (3,789 approved differences, 0 problems); the whole test suite in five processes (8,501 of 8,517 tests pass at once). 15 compare recorded output: only the page itself, with the new text about passwords, and one description of a filter differ, and their digests are new. One is about symbolic links and cannot run on this laptop, a missing Windows right, the same before. The ledger, boundary, inherited line, rule text and architecture gates pass.
- Limits: no live account was scanned. Rollback: revert the commit.

## The CI notices a changed look of the report (2026-12-31)

- [Ticket 39](.scratch/pci-01r/issues/39-visual-regression-gate.md), the first of PCI-07, E-93. The owner approved this ticket only; the others of the phase have no plan yet.
- **Before:** nothing compared the look of the HTML report. **After:** the gate `report_appearance` compares 17 views in both themes at 1440, 768 and 390 pixels with [approved images](docs/design/REFERENCE_IMAGES.md). It fails for one different pixel, a missing image, browser or font, and names view, theme and width. The report itself did not change.
- The browser is the headless shell 156.0.8078.4 of the pinned Playwright 1.64.1, and the fonts are those of Ubuntu 24.04. Both are checked by SHA-256. The online setup of the Linux CI downloads 126 MB more. No new Python dependency.
- The results in the report are a fixed synthetic file, so a new rule or another text of a rule changes no image. 102 images have 6.7 MB in Git, and each approved change of all pages adds as much.
- `tools/ci.py` downloads through `tools/ci_downloads.py` now, `actionlint` too, with the same checksums.
- Commits `2fa0c70ee` (gate) and `c6a230bd2` (images); the branch `ticket-39` had `c6a230bd2`. Checks: [CI run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52977843627) with every gate green on Linux and Windows; the whole test suite in four processes on Windows with Python 3.14 (8,500 of 8,501 pass; the other one is about symbolic links and cannot run on this laptop, as before); the ledger, boundary, inherited line and architecture gates.
- No file is governed by the [ledger](docs/pci/PROVENANCE-GOVERNANCE.md), so there is no entry. The number of inherited lines does not change.
- Limits: one AWS sample, Linux fonts, no print view and no other provider. Rollback: revert the commits; nothing depends on them.

## Two lists of AWS are up to date (2026-12-31)

- X-106 and X-108 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 115](.scratch/pci-01r/issues/115-lists-of-aws.md), E-88. **Accounts can have new findings of level "warning".**
- **Security policies of load balancers (X-106). Before:** 15 of the 47 policies that AWS has were unknown. **After:** all are known. `ELBSecurityPolicy-2015-05`, `ELBSecurityPolicy-FS-2018-06` and `ELBSecurityPolicy-FS-1-1-2019-08` permit TLS 1.0 or 1.1 and are findings; the other 12 are secure.
- **Addresses of AWS (X-108). Before:** the list of 2022-09-01. **After:** the one of 2026-12-31, with nine more Regions. A security group that admits a newer network of AWS has the finding for that, and no longer the one for unknown networks. 5.1 million IPv4 addresses that AWS does not list any more count as unknown now.
- The owner added the list as `data/aws/ip-ranges.json`; the product has the same file under its old path, and a test compares both.
- Checks, Python 3.14 on Windows: `tests/test_aws_address_ranges.py` (five cases fail with the list of 2022) and `tests/test_m08_alb_tls.py`; the comparison of the rules (3,788 approved differences, 0 problems); the whole test suite in five processes (8,484 of 8,486 tests pass at once). One is about symbolic links and cannot run on this laptop, a missing Windows right, the same before. The other compares recorded output: the finding for load balancers has the second address of AWS, and only its two digests are new. The ledger, boundary, inherited line, rule text and architecture gates pass.
- The folder `data/` is new at the top of the repository. `tools/ratchet/inherited.py` names it as one without production files; the number of inherited lines stays at 38,188.
- Limits: no live account was scanned. Both lists age again, and nothing updates them. Rollback: revert the commit of one list.

## AWS rulesets, and the rule files in piarun (2026-12-31)

- [Ticket 38](.scratch/pci-01r/issues/38-rulesets-profiles-filters.md) is done, E-89 to E-91. With it, all AWS rule files are written anew or our own.
- **No old CIS versions (E-91). Before:** the ruleset `cis-1.2.0`, and 145 entries of CIS 1.0.0, 1.1.0 and 1.2.0 in 50 AWS rules. **After:** none. `--ruleset cis-1.2.0` is an error; the partial profile `cis-foundations-7.1.0-partial` stays. Each rule that was on there is on in `default` or `detailed`. The field `compliance` of these findings is empty, and the OCSF export names the ruleset as the standard instead of the control.
- **`detailed` has six more rules, level "warning" (E-90, X-118). Scans with it can have new findings.** Before, it lacked them although `default` has them on.
- **Moved:** `ScoutSuite/providers/aws/rules` is `piarun/providers/aws/rules`. Whoever names a ruleset of the product by its path has to change the path; names such as `detailed` work as before. The other providers stay where they are.
- New texts for the descriptions of the rulesets, eight titles of S3 grants, 40 names of arguments and one title about RDS, by the separate writer from a [requirement](.scratch/pci-06/rulesets-requirement.md), with [notes](.scratch/pci-06/rulesets-notes.md).
- Five helper scripts in `tools/` are gone. `tools/aws_security_hub_export.py` reads results with our own reader; it was not run, because it writes to AWS.
- Inherited lines: PCI-06 6,891 before, 5,681 without the old CIS versions and with the new texts, 0 after the move; all phases 47,888 before, 38,188 after both tickets. **The 5,681 lines of the move are no replaced code:** only the format, addresses of AWS, names of dashboards and one product name are the same as in an upstream rule file. No rule file has a copied text; 89 have inherited conditions, each with a reason
- Checks, Python 3.14 on Windows: only old CIS numbers, titles and names of arguments, and the rules added to `detailed` differ from the state before, and no outcome or level does; all 361 files are the same byte for byte after the move; the comparison of the rules (3,788 approved differences, 0 problems); the whole test suite in six processes (8,456 of 8,457 tests pass; the one about symbolic links cannot run on this laptop, a missing Windows right, the same before); and the ledger, boundary, inherited line, rule text and architecture gates. The comparison of rules takes the level from `default` now, so four approved levels show that it hid. The first [CI on GitHub](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52967891355) with `15fddf6c7` failed in one gate, `xss_browser`, on both systems: `tools/verify_rule_texts.js` read only the old rule folder and found 550 of 1,220 texts. It reads both folders now, and fails if one is missing. All other gates passed there
- **The same for the other providers, [ticket 116](.scratch/pci-01r/issues/116-old-cis-versions.md):** the rulesets `cis-1.0.0`, `cis-1.1.0` and `cis-1.2.0` of Azure and `cis-1.0.0` and `cis-1.1.0` of Google Cloud are retired, and 274 old numbers in 197 rules of Azure, Google Cloud and Kubernetes are gone. Each rule that was on there is on in `default`. There are no numbers of the current versions yet, except in the partial AWS profile.
- Limits: no live account was scanned. Rollback: revert the commits, the last one first.

## An inline policy that allows everything (2026-12-31)

- X-113 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), [ticket 114](.scratch/pci-01r/issues/114-inline-policy-allows-everything.md), E-87. **Before:** an inline policy that allows every action on every resource had only the finding that an inline policy exists, level "warning". **After:** the new rule `iam-inline-policy-allows-full-privileges`, level "danger", with an ID each for users, groups and roles, in `default` and `detailed`. **Accounts can have new findings of level "danger".** `cis-1.2.0` and our own profiles stay as they are. No new permission.
- The outcomes are those of the rule for managed policies: `NotAction` has its own rule, a missing `Resource` is unknown, and only a condition about the request is a limit. Service-linked roles are no exception.
- No other rule changes its outcome, evidence or finding: shown with the synthetic accounts of before and the new rulesets. The synthetic IAM account has three more identities since then, so 44 recorded values of its evidence changed.
- A separate writer wrote the texts and conditions from a [requirement](.scratch/pci-06/inline-full-privileges-requirement.md), with [notes](.scratch/pci-06/inline-full-privileges-notes.md).
- Inherited lines: 47,851 before, 47,888 after, of them PCI-06 6,854 and 6,891. The 37 are paths, brackets, an address of AWS and the entries of the two rulesets; the owner approved the exception (E-87, [ledger](docs/pci/ledger/x113-iam-inline-full-privileges.json)).
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_iam_inline_full_privileges.py` (21 cases, all fail without the rule), the comparison of the rules (2,387 approved differences, 0 problems), the whole test suite in six processes (8,430 of 8,431 tests pass; the one about symbolic links cannot run on this laptop, a missing Windows right, the same before), and the ledger, boundary, inherited line, rule text and architecture gates. The CI on GitHub has not run yet, because nothing is pushed.
- Limits: no live account was scanned. Patterns such as `**` or `arn:aws:*`, and rights that only several statements give together, are not found, as in the rule for managed policies. Rollback: revert the commit.

## AWS rules about IAM and AWS KMS (2026-12-31)

- [Ticket 33](.scratch/pci-01r/issues/33-rules-iam-kms.md) is done: 38 rule files for users, groups, roles, policies, the password policy, the root user and AWS KMS have new titles, reasons, advice and conditions, and four are retired. Two are accepted samples. IDs and saved exceptions stay.
- **Repaired, E-86. Accounts can have new findings of level "danger" (X-112, X-116, conditions of policies) and "warning" (X-109, X-115):**
  - X-109. **Before:** a password or key that was never used counted as secure, however old it was. **After:** it counts from the day it was made or changed. Without that day it is unknown.
  - X-110. **Before:** the root user was reported if its password was not used for 90 days. **After:** only its access keys count.
  - X-111. **Before:** a root user without a password, key or certificate had two findings for missing MFA. **After:** it has none. If the status of a key is missing, the answer is unknown.
  - X-112. **Before:** `BoolIfExists` with `aws:MultiFactorAuthPresent` counted as MFA in the trust of another account. **After:** it does not, because AWS lets long-term access keys through with it.
  - X-114, X-116. **Before:** a refusal for an IAM group was found only in the partition `aws` and with the full name of an action. **After:** in every partition, with patterns and in any case. The exception for policies of service-linked roles works in every partition, too.
  - X-115. **Before:** a role for EC2 whose trust policy lists several services was never reported as unused. **After:** it is.
  - Decision C of E-68. **Before:** some conditions counted as a limit although every request of the identity meets them, such as the ARN or the organization of the caller, or a value of `*`. **After:** only a condition about the request counts, such as `iam:PassedToService`; the new operator `allowsEveryRequest` asks for it. `iam-assume-role-policy-allows-all` uses `allowsEveryone` like the rules for resource policies.
  - X-48. **Before:** a credential report that AWS does not have left only a line in the log. **After:** it is a gap, and the rules that need it are incomplete.
- Retired (decision A of E-68): `iam-human-user-with-policies`, `iam-service-user-with-password`, `iam-user-not-in-category-group` and `iam-user-not-in-common-group`. No ruleset had them on.
- **Levels, approved with E-71, in `default`, `detailed` and `cis-1.2.0`:** from "danger" to "warning": minimum length and reuse of passwords, use of the root user, unused credentials, old active keys, managed policies at a user and roles without MFA. From "danger" to "review": expiration (2) and kinds of characters (4) of passwords, and the four `iam-*-policy-allows-non-sts-action`. Our own profiles stay.
- The writer session wrote every text and condition from a [requirement](.scratch/pci-06/iam-requirement.md), with [notes](.scratch/pci-06/iam-notes.md). Runs in the engine showed one condition that answered differently, and the review showed two gaps in the requirement; all are corrected. Our own remediation of the rules for `iam:PassRole` said that AWS shows whether it is used, which is wrong, and is repaired.
- Inherited lines: 49,059 before, 47,851 after, of them PCI-06 8,062 and 6,854. Files with copied texts: 45 before, 3 after, all of them rulesets.
- Found on the way: X-113, no rule reports an inline policy that allows everything, repaired with ticket 114, see above. Open: X-117, the report shows the password length `1` for an account without a policy of its own.
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_iam_repairs.py` (121 cases; 43 of the first 116 fail with the rules of batch 3), `tests/test_limits_of_a_policy.py`, the comparison of the rules (2,378 approved differences, 0 problems; batches 1 to 3 changed no outcome), the whole test suite in six processes (8,389 of 8,390 tests pass; the one about symbolic links cannot run on this laptop, a missing Windows right, the same before), and the ledger, boundary, inherited line, rule text and architecture gates. Pushed to `main` as `94e02bbdc`; the [full CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52949493810) passed there
- Limits: no live account was scanned. The list of IAM actions on users is that of 2026-12-31, so a new action of AWS is found only by a pattern. Rollback: revert the commit of a batch.

## AWS rules about network services (2026-12-31)

- [Ticket 34](.scratch/pci-01r/issues/34-rules-network.md) is done: 45 rule files for EC2, VPC, CloudFront, the load balancers and Route 53 have new titles, reasons, advice and conditions, 62 rules in all with the two that are retired. One is an accepted sample. IDs and saved exceptions stay, except for the one named below.
- **Repaired, E-85. Accounts can have new findings of level "danger" (X-105) and "warning" (X-107):**
  - X-105. **Before:** a listener of a Classic Load Balancer with HTTP on port 443 counted as secure. **After:** it is reported like every other HTTP listener. TCP on port 443 stays secure.
  - X-107. **Before:** UDP ports such as 3389 or 1433, open to everyone, were reported by no rule, and TCP 21, 23 and 2049, UDP 53 and all ports together twice. **After:** each open port has one finding. A range such as 20 to 25 has one as a whole and one for each known port in it. Exceptions for `ec2-security-group-opens-TCP-port-to-all` and its UDP twin on the ports that are gone have no effect any more.
  - X-104. **Before:** domains under `.fr` and `.co.za` were reported as ones without a transfer lock, and names directly under `.au` and `.nz` were not. **After:** the list is that of AWS, read on 2026-12-30.
  - X-83. **Before:** `ec2-instance-types` never found a listed type. **After:** it does, if the argument is a list. Only the ruleset `detailed` has it on.
  - X-84. **Before:** `ec2-security-group-whitelists-non-elastic-ips` never decided. **After:** it does. No ruleset has it on. The item is the address now and not the entry around it.
- **In a ruleset of a user, an open port can lose its last finding:** `ec2-security-group-opens-port-to-all` leaves out TCP 21, 23 and 2049, UDP 53 and all ports together, because other rules report them. `default` and `detailed` have all of these rules on. A list of instance types as one text with commas still finds nothing; it has to be a list.
- Retired (decision A of E-68): `ec2-instance-in-security-group` and `ec2-security-group-whitelists-aws-ip-from-banned-region`. No ruleset had them on. An inherited test pair of the second one is gone with it.
- **Levels, approved with E-71, in `default` and `detailed`:** the rules for unencrypted EBS volumes and snapshots, the four `ec2-security-group-whitelists-*`, `elb-older-ssl-policy` and `elbv2-http-request-smuggling` change from "danger" to "warning"; `route53-domain-transferlock-not-authorized` from "danger" and the two rules for instance types from "warning" to "review". Our own profiles stay.
- The writer session wrote every text and condition from a [requirement](.scratch/pci-06/network-requirement.md), with [notes](.scratch/pci-06/network-notes.md). Runs in the engine showed two mistakes in the requirement and six conditions that answered differently for made-up data; all are corrected. Six of our own older texts contradicted a page of AWS or were wrong for one kind of load balancer, and are repaired.
- Inherited lines: 49,671 before, 49,059 after, of them PCI-06 8,674 and 8,062. Files with copied texts: 89 before, 45 after.
- Found on the way and open: X-106, 15 of 47 TLS policies of AWS are not in our list, so such listeners are unknown; X-108, the list of AWS addresses is of 2022. Both are repaired since then, see above.
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_network_repairs.py` (84 cases for ports, listeners, domains and instance types), the comparison of the rules (1,396 approved differences, 0 problems; batches 1 to 4 changed no outcome), the whole test suite in five processes (8,228 of 8,231 tests pass; two counted the retired rules and pass since that was corrected, and one about symbolic links cannot run on this laptop, a missing Windows right, the same before), the same names of all tests with two hash seeds, the text checks of the report, and the ledger, boundary, inherited line, rule text and architecture gates. The browser part of the report check does not run on Windows. No new permission. Not tried with a real account. Pushed to `main` as `e5025b3c6`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52868570797): all 8,231 tests pass on Linux and on Windows, also the one about symbolic links. Rollback: revert the commit of a batch.

## Patterns of actions mean the actions that AWS has (2026-12-30)

- [Ticket 109](.scratch/pci-01r/issues/109-wildcards-of-actions.md), X-99, E-83 and E-84. **Before:** an open `s3:*Object` was also a finding of `List`, and `s3:RestoreNothing` or `s3:CreateJob` none at all. **After:** a [table of the 183 actions of Amazon S3](docs/pci/PCI-06/ACTION-TABLE.md) decides which kinds a pattern means, and `s3-bucket-world-policy-other` reports every other action, also one that AWS does not have.
- **Accounts can have fewer wrong and more new findings of level "danger".** Some new ones are about actions that open nothing today; the text says so. `s3:?*` is one finding in place of five, so exceptions for the five have no effect on it. Statements that write their actions of the four kinds out in full do not change.
- Exceptions: a finding of a kind that is gone leaves its entry without effect. Rule IDs and item keys stay. No new permission, and no request during a scan. The rules for IAM, SES, SNS and SQS ask for full names and answer as before.
- **In a ruleset of a user, a statement can lose its last finding.** Without `s3-bucket-world-policy-other`, an open `s3:*MultipartUpload` has none; before, the four kinds reported it under a wrong name. Without `s3-bucket-world-policy-star`, `s3:?*` has none, like `s3:*`. `default` and `detailed` have all six entries on, and no statement loses its last finding there. `cis-1.2.0` has `star` only and gains `s3:?*`.
- A user's own rule with a pattern in `containAction` gets the same reading for Amazon S3. New operator `containActionBesides` in the [rule format](docs/pci/RULE-FORMAT.md).
- **The table is looked at again by 2027-06-30.** Until then, a pattern that fits known actions and a new one has the findings of the known ones only.
- Checks, Python 3.14 on Windows, together with ticket 36 (`b84bf8e71`) and ticket 111: the whole test suite in six processes, 8,147 of 8,148 tests pass. The one about symbolic links cannot run on this laptop, a missing Windows right. All gates of ticket 35 without a problem. Made-up statements before and after: every changed finding is an approved one. An [independent review](.scratch/pci-06/any-other-action-review.md) by a separate agent: accept, after it found that the first version was far too slow. Not tried with a real account, a built package or a browser, and the CI has not run for this. Rollback: revert the commit.

## An open bucket policy statement with actions of several kinds (2026-12-30)

- [Ticket 111](.scratch/pci-01r/issues/111-s3-statements-of-several-kinds.md), E-79. **Before:** a statement for everyone with `s3:GetObject` and `s3:RestoreObject` had the finding of `Get` only, and an exception for it hid the rest. **After:** `s3-bucket-world-policy-other` reports the other actions too, as a finding of its own. `s3:*` stays one finding, of `s3-bucket-world-policy-star`. **A ruleset of a user that switches this rule off has no finding for `s3:*`, as since E-75.**
- **Accounts can have more findings of level "danger" in `default` and `detailed`. That corrects the coverage; the statements were open before.** If the principal or condition of such a statement cannot be read, the rule now says so and does not call it secure.
- Rule IDs, item names, item keys and levels stay. Saved exceptions with a key hold for what they were given for, and for nothing new. An old entry without a key names a position, and the report calls it uncertain. [Table](docs/pci/PCI-06/S3-OTHER-ACTIONS.md#statements-with-actions-of-several-kinds). No new permission. Azure, Google Cloud and Kubernetes are not touched.
- A separate session wrote the condition and the texts from a [requirement](.scratch/pci-06/several-kinds-requirement.md). No inherited line was added.
- Ticket 109 is not done by this, see above.
- Checks, Python 3.14 on Windows: the whole test suite in six processes (8,014 of 8,015 tests pass; the one about symbolic links cannot run on this laptop, a missing Windows right, the same on `main`); 20,060 made-up statements with the old and the new rule: 2,525 more findings, none lost, 3,016 that were called secure are unknown now, because nobody can read who is meant; architecture, ledger, inherited lines and rule texts without a problem. An [independent review](.scratch/pci-06/several-kinds-review.md) by a separate agent: accept. Not tried with a real account or in a browser, and the CI has not run for this. Rollback: revert the commit.

## AWS rules about logging and configuration (2026-12-30)

- [Ticket 36](.scratch/pci-01r/issues/36-rules-logging.md) is done: 25 rule files for CloudTrail, CloudWatch, AWS Config and CloudFormation have new titles, reasons, advice and conditions. Two of them are accepted samples. `cloudtrail-not-configured` was ours already. IDs, items and saved exceptions stay.
- **X-102, E-81. Before:** a trail that records only reading, only writing or only some calls of Amazon S3 or AWS Lambda counted as one that records every data event. **After:** `cloudtrail-partial-data-logging` reports it. **Accounts can have new findings.** One selector for reading and one for writing are complete together, because a trail records what matches any selector.
- **X-101, E-81. Before:** the same rule also reported a stopped trail and one without any data events, which two other rules report. **After:** one finding for one cause. In `default` and `detailed` all three rules are on, so nothing is lost there. Our profile `aws-security-focused-2026-11` had no rule for a stopped trail, so it gets `cloudtrail-no-logging` with level "danger" and the version `2026.11.1` (E-82). **It can have new findings of that level.**
- **Levels, approved with E-71, in `default`, `detailed` and `cis-1.2.0`:** `cloudtrail-no-encryption-with-kms` and the 14 rules `logs-no-alarm-*` change from "danger" to "warning", `cloudformation-stack-with-role` from "danger" to "review". Our own profiles stay.
- The writer session wrote every text and condition from a [requirement](.scratch/pci-06/logging-requirement.md); its notes are for [batch 1](.scratch/pci-06/logging-notes.md) and [batch 2](.scratch/pci-06/filter-notes.md). A run in the engine showed two mistakes in the requirement, which are corrected. Four of our own older texts contradicted a page of AWS and are repaired.
- One of these differences is **not confirmed by the owner yet:** `cloudtrail-duplicated-global-services-logging` loses a finding for a made-up entry that is a link and a whole trail at once. The collector makes no such entry.
- Inherited lines: 50,009 before, 49,671 after, of them PCI-06 9,012 and 8,674. Files with copied texts: 114 before, 89 after.
- Found on the way: X-103, the report has no status `review` for rules whose level comes from the ruleset. It was so before for 37 rules; open.
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_data_event_coverage.py` (14 kinds of selectors passed wrongly before the repair, and each cause has one finding), the 14 filters of AWS against the 14 rules, the comparison of the rules (529 approved differences, 0 problems), the whole test suite in four processes (8,056 of 8,057 tests pass; one about symbolic links cannot run on this laptop, a missing Windows right, the same before), the same names of all tests with two hash seeds, the text checks of the report, and the ledger, boundary, inherited line, rule text and architecture gates. The full run found three tests that the earlier commits of this ticket had broken; they are repaired. The browser part of the report check does not run on Windows. No new permission. Not tried with a real account. Pushed to `main` with tickets 109 and 111 as `7f2d5e0fe`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52844300395): **failed on Linux and Windows**, although all 8,148 tests passed on each. A test of ticket 109 made names from sets, whose order differs between processes, so the check that no process sees other tests stopped the run. Every other step passed. Repaired: the names are the same with three hash seeds. The [full run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52848414485) of the repair, `9ac43bb57`, **passed on Linux and Windows**. The Linux job needed a second attempt, because the download of actionlint from GitHub failed with error 502 before any test.

## Filter patterns of AWS are recognised (2026-12-30)

- X-86 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), E-80, part of [ticket 36](.scratch/pci-01r/issues/36-rules-logging.md). **Before:** the scan recognised none of the 14 filter patterns that AWS publishes for security events, because it compared every space. Whoever followed the AWS page stayed flagged. **After:** spaces outside quotation marks do not count, and AWS's own form of four patterns is known too, so all 14 are recognised.
- **Findings change:** those of the 14 rules `logs-no-alarm-*` (`detailed`, `cis-1.2.0`) go away where such a filter exists. `cloudwatch-security-metric-alerting-missing` (`default`) **can have a new finding**, if a filter that is recognised now has no alarm for its metric; before, it said that the pattern is unknown.
- Order, capitals, operators and further terms still count, so no pattern that can mean something else passes. That spaces mean nothing is not stated by AWS; its pages show the same patterns with different spaces.
- Not repaired, by decision of the owner: a filter without an alarm still counts for the 14 rules (X-85, [ticket 113](.scratch/pci-01r/issues/113-alarms-for-metric-filters.md)). Found on the way: X-101 and X-102, both about data events of CloudTrail and open.
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_filter_patterns.py` with the 14 patterns as AWS gives them (18 of its 29 tests failed before the repair) and patterns that must not count, 802 tests in the files that name CloudWatch or metric filters, the ledger, boundary, inherited line and architecture gates. No new permission. Not tried with a real account. Rollback: revert the commit.

## A rule for the other actions of Amazon S3 (2026-12-30)

- X-98 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), E-77. **Before:** a bucket policy statement that lets everyone do only something else than `Get`, `List`, `Put` or `Delete`, such as `s3:RestoreObject`, had no finding. **After:** the new rule `s3-bucket-world-policy-other`, level "danger", in `default` and `detailed`. **Accounts can have new findings.** `cis-1.2.0` and our own profiles stay as they are.
- It knows the 18 actions that AWS defines for a bucket or an object on 2026-12-30. The list is in the rule file and in `tests/test_s3_open_actions.py`, and has to be compared with the [reference of AWS](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazons3.html) from time to time. **For 7 of the 18 it is not confirmed that a bucket policy can allow them** ([table](docs/pci/PCI-06/S3-OTHER-ACTIONS.md)); the text of the finding says so, and [ticket 110](.scratch/pci-01r/issues/110-s3-actions-not-confirmed.md) is open.
- A statement that one of the five entries beside it reports is not reported again. So their IDs, findings and saved exceptions stay. **The price:** a statement with `s3:GetObject` and `s3:ReplicateObject` has the finding of `Get` only ([ticket 111](.scratch/pci-01r/issues/111-s3-statements-of-several-kinds.md)). No new permission.
- The writer session wrote the texts and the conditions from a [requirement](.scratch/pci-06/other-actions-requirement.md). The first version took two unnecessary checks over from the rules beside it. They are gone, with the same outcome for 7,560 made-up statements.
- Inherited lines: 50,003 before, 50,009 after, of them PCI-06 9,006 and 9,012. The six are prescribed by the format; the owner approved the exception (E-78, [ledger](docs/pci/ledger/x98-s3-other-actions.json)). The numbers of the audited commit do not change.
- Found on the way: X-99, patterns such as `s3:*Replication` get the wrong finding ([ticket 109](.scratch/pci-01r/issues/109-wildcards-of-actions.md)), and X-100, `Allow` with `NotPrincipal` cannot be decided ([ticket 112](.scratch/pci-01r/issues/112-allow-with-notprincipal.md)). Not repaired here.
- Checks, Python 3.14 on Windows: `tests/test_s3_open_actions.py` with vulnerable, secure, absent and unreadable policies, the whole test suite in several processes (7,978 of 7,979 tests pass; one about symbolic links cannot run on this laptop, a missing Windows right, the same before), the same names of all tests with two hash seeds, and the gates of ticket 35. An [independent review](.scratch/pci-06/other-actions-review.md) by a separate agent: accept after fixes, worked in. Not tried with a real account. Pushed to `main` as `4a0ff1d32`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52825403522): Windows passed, all 7,979 tests; **Linux failed** with one test of the Piarun Security Report, which has nothing to do with this rule. It looked for the text `b-3` in a document with a random `batch_id`, which contains it by chance in about 0.8 % of all runs. The name in the test is another one now. With that, `bfffb7b7e`: [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52827074592) passed on Linux and Windows, 7,979 tests on each. Rollback: revert the commit.

## S3 access logs through CloudWatch Logs (2026-12-30)

- X-97 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), E-76. **Before:** `s3-bucket-no-logging` knew only a target bucket, so a bucket whose access logs go to CloudWatch Logs was reported. **After:** such a bucket has no finding, and the report shows where its deliveries go.
- **New permissions, approved by the owner:** `logs:DescribeDeliverySources` and `logs:DescribeDeliveries`, both of the level "List". **Replace both files of the [policy](docs/aws-policy/README.md):** one other action moved from the first to the second. With the old policy the finding stays, and the report names the refused question as a gap.
- New fields of a bucket: `log_delivery_status` (`configured`, `none`, `unknown`) and `log_delivery_destinations`. One request for each Region with buckets, and a second one only where S3 access logs have a source. Older reports have no such field and keep their findings.
- The writer session changed texts and condition from a [requirement](.scratch/pci-06/log-delivery-requirement.md). Three approved differences, all from one made-up bucket.
- Checks, Python 3.14 on Windows: `tests/contract/test_aws_s3_log_delivery.py`, the recorded collection of S3 (only the new fields and the new request), the tests of policy and catalogue, all tests that read rule files, and the gates of ticket 35. Not tried with a real account. Pushed to `main` with the two entries below. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52807938278): **failed on Linux and Windows**, although all 7,938 tests passed on each. The test of X-96 made names from a set, whose order differs between processes, so the check that no process loses a test refused the run. The names are fixed now, and the whole suite has the same names with different hash seeds. Rollback: revert the commit, and the policy with it.

## Better advice for RDS, and every action of Amazon S3 (2026-12-30)

- X-95 and X-96 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), E-75. The writer session changed texts and conditions from a [requirement](.scratch/pci-06/advice-and-actions-requirement.md).
- **X-95:** only the remediations and references of `rds-instance-single-az` and `rds-instance-no-minor-upgrade` changed. The first advised to convert a production instance directly, which AWS advises against. Both now have a way for Aurora.
- **X-96, before:** an open bucket policy statement with `S3:*` or with `NotAction` had four findings of `s3-bucket-world-policy-arg`; the rule for all actions had none or was unknown. **After:** one finding of `s3-bucket-world-policy-star`. **Accounts with such statements have fewer findings of level "danger" for the same fault**, and their saved exceptions for the four rules have no effect on the new finding.
- The new operator `containEveryAction` is in the [rule format](docs/pci/RULE-FORMAT.md). Old operators answer as before. A user's own ruleset does not have to change.
- X-97 and X-98, which was found here, are repaired, see above.
- Checks, Python 3.14 on Windows: `tests/test_s3_open_actions.py`, the operator tests, all tests that read rule files, the comparison (no new difference; its made-up data has neither form), and the gates of ticket 35. The full CI is named in the entry about S3 access logs above. Rollback: revert the commit of each repair.

## Two repaired rules for RDS instances (2026-12-30)

- X-93 and X-94 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), E-74. The writer session changed texts and conditions from a [requirement](.scratch/pci-06/rds-repairs-requirement.md).
- **X-93, before:** `rds-instance-no-minor-upgrade` skipped SQL Server Standard. **After:** it judges every engine. **Accounts can have new findings of level "danger"**, and an instance of this edition without a value is unknown and no longer secure.
- **X-94, before:** an instance of a new Aurora cluster could look unencrypted, because `StorageEncrypted` is false with a key that AWS owns. **After:** `StorageEncryptionType` is collected from the same answer of `DescribeDBInstances`, without a new request or permission, and the report shows it. `sse-rds` is no finding of `rds-instance-storage-not-encrypted`. Without a type, as in older reports or with an older SDK, the finding stays.
- **Differences:** three approved ones for each rule, all from one made-up instance each. The recorded collection of RDS has the new field and nothing else. No rule about DocumentDB, Neptune or snapshots is affected.
- Checks, Python 3.14 on Windows: `tests/test_rds_rule_repairs.py`, all tests that read rule files, the comparison, and the gates of ticket 35. The full CI is named in the entry about S3 access logs above. Rollback: revert the commit of each repair.

## AWS rules about storage and databases (2026-12-30)

- [Ticket 35](.scratch/pci-01r/issues/35-rules-storage-databases.md), for Amazon RDS, Amazon Redshift and Amazon S3. **Before:** 22 of the 24 rule files had texts or conditions of Scout Suite. **After:** a separate session wrote 21 anew from a [requirement](.scratch/pci-06/storage-requirement.md), without seeing the old files; three of them are accepted samples. The other two files are our own rules and stay.
- **Retired** (decision A of E-68): `rds-postgres-instance-with-invalid-certificate`, which only `detailed` used. In a user's own ruleset it gives the message that there is no such file, and never a pass.
- **Levels** in `default` and `detailed`, as approved (E-68, E-71). **Now "danger":** `redshift-cluster-publicly-accessible`, `msk-cluster-publicly-accessible` and `s3-bucket-AllUsers-read`. **Now "warning":** `efs-filesystem-not-encrypted`, `rds-instance-single-az` and `redshift-cluster-no-version-upgrade`. Our own profiles keep their levels.
- Otherwise the outcomes are the same: no new difference with made-up data and all synthetic accounts. No copied text. The conditions that were written ask the same as before, each with a reason in the record.
- **Report and evidence:** only titles, rationales and references of these rules differ, the remediations of `s3-bucket-no-logging` and `s3-bucket-world-policy-star`, and the levels above. **Inherited lines:** PCI-06 has 9,010 instead of 9,239.
- Found on the way, mostly by the writer: X-93 to X-97 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), They are repaired, see above.
- Commit `ab93cd221` left the list of rules with proposals that were already done, so seven tests of the list failed. `47c45d7e2` repairs it. Neither was pushed alone.
- Checks, Python 3.14 on Windows: `tools/compare_rules.py`, `pci_rule_texts.py`, inherited lines, ledger, boundaries, ratchet, `verify_rule_texts.js`, and the tests that use these rules. Commits `a79160e10` to `a8e53d09f`, pushed to `main`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52786225292): **failed on Linux and Windows** in two tests that count rule files and did not know the retired rule. All others passed. `e614e7df6` repairs the two counts. Rollback: revert the commits; the retired rule, the levels and each batch have their own.

## Formatting of rule texts in the report (2026-12-30)

- X-92 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), for all providers. **Before:** the report showed tags such as `<code>` in rationales and remediations as text, in 150 rule files. **After:** seven plain tags without attributes are shown as formatting. Everything else stays escaped, see the [audit](docs/modernization/M09_B_XSS_AUDIT.md#formatting-in-the-texts-of-rules-2026-12-30).
- No rule, text, finding or report field changed, only the display.
- Checks: `tools/verify_rule_texts.js` with 18 hostile texts and all 1,213 texts of rules, new in the XSS gate; four deliberate faults make it fail. A synthetic report in Chrome: the formatting is right, a hostile text runs nothing, no external request. The XSS and end-to-end gates passed. Rollback: revert the commit.
- Commit `efc550a46`, pushed to `main` with the repair of X-90 (`cee206d4d`). [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52778080651): **passed on Linux and Windows**, 7,867 tests on each. The DOM check in Chromium runs on Linux only, and passed there.

## AWS rules about messaging and certificates (2026-12-30)

- [Ticket 37](.scratch/pci-01r/issues/37-rules-messaging-compute.md), done in two steps. **Step 1, before:** seven rule files for ACM, SES, SNS and SQS had texts and conditions of Scout Suite. **After:** a separate session wrote them anew from a [requirement](.scratch/pci-06/messaging-requirement.md), without seeing the old files. Two of them are accepted samples. The eighth file, `acm-certificate-with-close-expiration-date`, is our own rule and stays.
- Outcomes are the same: 0 differences with made-up data and all synthetic accounts. No copied text. The seven conditions ask the same as before, each with a reason in the record.
- **Report:** only titles, rationales and references of these rules differ. **Evidence:** the same for the old data, for all 353 rules with evidence. **Inherited lines:** PCI-06 has 9,239 instead of 9,385.
- The generator of made-up data now sees when an object that is there already answers the next question too. Without this, it found no insecure data for the three rules of step 2.
- Found on the way: X-89 to X-91 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md). X-89 and X-91 are open. **X-90 is repaired:** the advice for open policies of SES no longer names IAM Access Analyzer, which does not know SES. Its claim about a missed problem was wrong: AWS itself limits an SES policy for everyone with `aws:PrincipalOrgID`, so the rule stays, and a test covers this case.
- **Step 2 changes findings** (decision C of E-68, and E-73). The three rules for open policies of SES, SNS and SQS ask the operator `allowsEveryone`, and not only for names of condition keys. **New findings of level "danger":** conditions that hold only a wildcard, a role name in any account, or a key that names no caller, such as `aws:CalledVia`. **No finding any more:** a fixed IP range, VPC, VPC endpoint or source organization. A statement without a principal, or with an unreadable condition, is unknown.
- The operator takes a fixed account with any Region for a limit, with the ARN operators only. This is a commit of its own and also holds for the S3 rules.
- Seven approved differences for synthetic accounts, all for statements without a principal. The report of the synthetic scans is the same; the evidence differs only for these three rule files.
- Checks, Python 3.14 on Windows: `tools/compare_rules.py`, `pci_rule_texts.py`, inherited lines, ledger, boundaries, ratchet, flake8, and the tests that use these rules. Rollback: revert the commits, step 2 alone or both.
- Commits `56535ddba`, `71b94bfc9` and `7b297915f`, pushed to `main`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52763088459) for `7b297915f`: **passed on Linux and Windows**, 7,864 tests on each.

## Shared conditions and display filters of the AWS rules (2026-12-30)

- [Ticket 108](.scratch/pci-01r/issues/108-shared-conditions.md). **Before:** 10 condition files and 5 display filters came from Scout Suite, and 58 rules and filters use them. **After:** a separate session wrote 9 conditions and 4 filters anew from a [requirement](.scratch/pci-06/shared-requirement.md), without seeing the old files. One further condition file avoids a repetition: 49 lines instead of 153. The last two files belong to X-82 and have an own commit.
- Outcomes are the same: 0 differences with made-up data and all synthetic accounts. No copied text. Nine conditions ask the same as before, because the fields and outcomes leave no other way; each has its reason in the record.
- **X-82 is repaired:** the display filter `ec2-instance-with-open-nacls` listed no instance, and now lists those with a public address behind a network ACL that lets everything in. Three approved differences. Open: X-83 to X-88.
- The titles of the five display filters in the report are new. File names, IDs and items stay.
- The generator of made-up data now understands an optional group in a pattern. Without this, no data showed an insecure answer for eight rules.
- Checks: `tools/compare_rules.py`, `pci_rule_texts.py`, ledger, boundaries, ratchet, links, and the tests that use these rules. Rollback: revert the commits.
- Commits `36141bd4c` and `969190a1e`, pushed to `main`. [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52731577775): **failed on Linux and Windows**, because three records had not been renewed: the digests of the report, those of the evidence, and the number of inherited lines. No outcome of a rule was wrong.
- The records are renewed since. **Report:** only the titles of the display filters differ, and one empty text is `null` now. **Evidence:** 20 rules have other made-up data; the new rules give the old evidence for the old data, for all 353 rules with evidence. **Inherited lines:** PCI-06 has 9,385 instead of 9,603.
- Commit `70af1fa43`, pushed to `main`. [Full Offline CI, started by hand](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52734181211): **passed on Linux and Windows**.
- [The run of the push itself](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52734139884) failed on Linux in one gate, as expected: it compares the inherited lines with the number that was missed in `969190a1e`. A run started by hand compares with the commit before. All tests passed in both runs.

## List of the AWS rules and guide for their texts (2026-12-29)

- [Ticket 32](.scratch/pci-01r/issues/32-rule-list-and-texts.md), done. **Before:** no list said why a rule exists and why it has its level. **After:** [392 rule IDs](docs/pci/PCI-06/RULE-LIST.md) with requirement, source, level and reason, a [guide](docs/pci/PCI-06/WRITING-GUIDE.md) for the texts, and requirements for ten samples. No rule, ruleset or level changed.
- The owner accepted the [ten samples](.scratch/pci-06/samples.md) and all eight changes of levels, L1 to L8, for 50 rule IDs (E-71). Neither is in the product yet: they follow with tickets 33 to 37. Open: X-82 to X-86.
- The samples have the same outcomes as the rules of today (21 rule IDs, all synthetic accounts) and no copied text. Found on the way: X-86, a false alarm for filters with the patterns of the AWS page.
- Checks: `tests/test_aws_rule_list.py` compares the list with the rulesets (389 passed); links, ledger, boundaries, ratchet, rule texts. In the CI with ticket 108. Rollback: revert the commit.

## Checks for the new AWS rules (2026-12-29)

- [Ticket 107](.scratch/pci-01r/issues/107-rule-reference.md) (E-69), the first of PCI-06. **Before:** nothing compared a rewritten rule with the former one, and 29 inherited rules that are kept had no case. **After:** [two tools](docs/pci/PCI-06/README.md) compare outcomes
  with `c1112d05d` and search for copied texts and conditions, and 32 cases describe the 29 rules. Tests and tools only: no rule, ruleset, condition file or permission changed, and no scan result.
- Found with synthetic accounts and open for the owner: [X-82 to X-85](docs/pci/PCI-02/DISAGREEMENTS.md), four faults of rules and a filter outside the default ruleset.
- Checks, Python 3.14.4 on Windows: the new tests, every test file that uses the changed helpers, and the tests of the CI tools passed; flake8, ratchet, boundaries, ledger, inherited lines and both new tools without a problem. The full suite ran in the CI.
  Thirteen deliberate changes each make the comparison fail. New texts in all 147 inherited rules: 0 differences in 111 seconds.
- Commit `fe1e8ca9c`, pushed to `main`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52622513236): passed on Linux and Windows, with both tools in the Linux job.
- Limits: the comparison shows equal answers for synthetic data only. Rollback: revert the commit.

## PCI-06 is planned and approved (2026-12-29)

- [Plan](.scratch/pci-06/spec.md) for the AWS rules, tickets 32 to 38, [107](.scratch/pci-01r/issues/107-rule-reference.md) and [108](.scratch/pci-01r/issues/108-shared-conditions.md). The owner approved all seven recommendations (E-68), among them the 36 rules that are not enabled by default (Q-04) and the terms of the sources (Q-06). **Nothing has started, and no rule, ruleset or code changed.**
- Counted at `c1112d05d`: 9,603 inherited lines in 366 files. 193 rule files are our own and are not rewritten (E-47); of the 147 inherited ones only titles, reasons, conditions and references are replaced, and what we added to them stays.
- Checks: links of the plan, ratchet, boundaries, ledger, inherited lines. Documentation only; no scan, no CI run. Rollback: revert the commit.

## Kubernetes parallel development boundary (2026-12-29)

- Decision E-64: [ticket 58](.scratch/pci-01r/issues/58-kubernetes-evaluation.md) may be decomposed and implemented in an isolated branch/worktree in parallel with the AWS workstream on the owner's separate start instruction. The existing provider, inventory and engine contracts provide a starting foundation; verify them against the recorded branch base. Keep shared changes coordinated and deferred to integration.
- [Ticket 49](.scratch/pci-01r/issues/49-aws-gate.md) remains mandatory for integration into `main` and switching the KSPM adapter, but does not block isolated implementation or depend on it. [Ticket 48](.scratch/pci-01r/issues/48-two-distributions.md) keeps the AWS-only artefacts independent of the new KSPM implementation and SDK. All existing quality, provenance, licensing, rollback and owner acceptance gates remain in force.
- Checks: documentation links, Markdown, decision and tracker consistency, documentation-only diff. No scanner implementation, tests, live scan, CI or deployment for this documentation change. Rollback: revert the documentation commit.

## Kubernetes independence requirements (2026-12-29)

- Decision E-62: [PCI-10A](.scratch/pci-10a/spec.md) replaces the evaluation-only scope of [ticket 58](.scratch/pci-01r/issues/58-kubernetes-evaluation.md).
  The future implementation is an independent KSPM capability for managed and self-managed clusters, based on modern security coverage rather than inherited feature parity.
- Requirements: official Kubernetes SDK, API Discovery, read-only RBAC, reuse of the Piarun Assessment Engine, independently authored rules and provenance, preserved external contracts,
  existing quality gates and licensing obligations. No implementation or other provider decision changed. At E-62, implementation remained blocked by the AWS gate and explicit owner start; E-64 above supersedes the first dependency for isolated work only.
- Checks: documentation links, Markdown, decision and tracker consistency, documentation-only diff. No scanner tests, live scan, CI or deployment for this documentation change.
  Rollback: revert the documentation commit.

## Azure and Google Cloud are no longer frozen (2026-12-26)

- Decision E-56: SDKs, collectors and rules of these providers may be updated. The larger work is in tickets 50 to 57.
- [Ticket 62](.scratch/pci-01r/issues/62-azure-identity-advisory.md): `azure-identity` 1.27.1 instead of 1.5.0 closes CVE-2024-35255. All ways to sign in work as before with made-up answers; no real Azure account was used. Rollback: revert.

## Findings for Piarun Security Report, sender side (2026-12-26)

- PCRI-01, [specification](.scratch/cloud-report-integration/spec.md), apart from the PCI phases. **Before:** findings went to other systems as CSV, JSON Lines, SARIF or OCSF. **After:** `scout-report export-security-report` writes a
  file of [contract v1](.scratch/cloud-report-integration/contract-v1.md) offline, and `send-security-report` sends it over TLS with a client certificate, after a confirmation. [Use](docs/security-report-integration.md), [handover](.scratch/cloud-report-integration/sender-handover.md).
- Not changed: scans, rules, results schema 1, other exports, permissions, dependencies, the contract. All providers can be exported. A scan or an export never sends anything.
- **Joint test with the receiver passed on 2026-12-26**, on one computer, with synthetic results and a disposable database and certificates: [results](.scratch/cloud-report-integration/sender-handover.md#joint-test-2026-12-26).
  The first run found faults in the receiver only; they are repaired there. The sender and the contract did not change. **Not in use yet:** no real installation was set up, and a Google Cloud file was not sent.
- The separate review found and repaired six faults: a pattern whose time grew with the square of a hostile text, a value that was lost if a resource has dots in its name, no message after an interrupted transfer, messages without the
  rule, results that count more unknown items than they name, and an output file in OneDrive that was taken for a link.
- Checks on Windows (Python 3.14.4, OpenSSL 3.0.19): 706 related tests, all 25 synthetic accounts of three providers, nine groups of real TLS, wheel and source distribution, ratchet, boundaries, ledger, inherited lines (no new ones), flake8.
  On Linux (WSL, Python 3.14.10, OpenSSL 3.5.10): the new tests and the TLS groups. The Google Cloud account needs `pkg_resources`, which the local environment lacks, so it ran with setuptools 80.9.0. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51953290867) at `2b1f0843e`:
  every gate passed on Linux and Windows, with 6,195 tests each, the TLS groups on Linux, and the Google Cloud account without a workaround.
- Commit: `8c29c6741`. Rollback: revert it; no saved data depends on it.

## PCI-05 has started: a record of today's AWS collection (2026-12-26)

- [Plan](.scratch/pci-05/spec.md) approved (E-50): own code is moved and not written again. [Ticket 104](.scratch/pci-01r/issues/104-collection-reference.md) is done. **Before:** a resource that a collector loses could go unnoticed. **After:** 27 services have a record of resources, gaps, requests and refusals,
  made from generated answers with every field of the SDK. No production code changed.
- Found and repaired by decision of the owner (E-51, [ticket 105](.scratch/pci-01r/issues/105-collection-repairs.md)): eleven AWS listings read one page only, and a refused list of security groups cost the whole report. **Accounts with long lists can have more findings.**
- [Ticket 22](.scratch/pci-01r/issues/22-provider-runtime.md): AWS modules have an independent base in `piarun/providers/aws`. **Before:** 208 modules used helpers of Scout Suite. **After:** the same results and the same speed with own code, proven by the records. Its author has not read the inherited base.
- [Ticket 23](.scratch/pci-01r/issues/23-aws-authentication.md): AWS sign-in, names, ARNs and the table of services are own code. Same options and exit codes. **New:** credentials in the text of a sign-in error are replaced by `***`.
- [Ticket 24](.scratch/pci-01r/issues/24-move-local-aws-modules.md): 131 own AWS files moved to `piarun`, not rewritten. Same results. 20 own files stay until the inherited parts that they use are replaced.
- [Ticket 25](.scratch/pci-01r/issues/25-aws-collectors-iam-kms.md): IAM and KMS are collected by own code, with the same results. Repaired with approval of the owner: a refused detail no longer costs all IAM users, roles or policies (X-45), and customer policies that are attached to nothing
  are collected (X-04). **Accounts can have more findings.** The published AWS policy grants two list actions that were missing. Rollback: revert the commits that the ticket names.
- [Ticket 26](.scratch/pci-01r/issues/26-aws-collectors-network.md): EC2, VPC, both kinds of load balancers, Direct Connect, Route 53 and CloudFront are collected by own code. **Before:** 1,128 inherited lines, and 424 in lists of names. **After:** none, with the same resources, gaps, requests and findings in 73
  compared scans, and the same permissions. Names of protocols come from IANA. Then eight faults were repaired by decision of the owner (E-57): what is in VPCs stays if
  AWS refuses their list, a throttled page costs only itself in every AWS service, and secrets in user data that is encoded twice are found. **Accounts can have more findings.** Rollback: revert the commits that the ticket names.
- [Ticket 27](.scratch/pci-01r/issues/27-aws-collectors-storage-databases.md) (2026-12-28): S3, EFS, RDS, Redshift, ElastiCache and DynamoDB are collected by own code. **Before:** 921 inherited lines. **After:** none, with the same results in 156 compared scans and the same permissions. Then X-45 was repaired for every service that it names (E-58),
  also ACM, CodeBuild, EMR, SES and SQS: a refused detail no longer costs the whole resource. **Accounts with refusals can have more findings.** X-58 was repaired after it (E-60): an RDS snapshot no longer hides another one with the same name. Open for the owner: X-59. Rollback: revert the commits that the ticket names, the last one first.
- [Ticket 28](.scratch/pci-01r/issues/28-aws-collectors-logging.md) (2026-12-28): CloudTrail, CloudWatch, AWS Config, CloudFormation and CodeBuild are collected by own code. **Before:** 405 inherited lines. **After:** none, with the same results in 59 compared scans, the same permissions, and half as many `DescribeStacks` requests. Repaired afterwards (E-59, E-61): X-62 to X-64, X-66 and X-67, so that missing fields, unread templates, refused answers and failed pages cost only themselves and are shown as unknown.
  Commits `3256ff738` to `161d06005`, local `main` only. Open for the owner: X-62 to X-65. Rollback: revert the commits that the ticket names, the last one first.
- [Ticket 29](.scratch/pci-01r/issues/29-aws-collectors-messaging-compute.md) (2026-12-28): SNS, SQS, SES, Lambda, EMR, ACM and Secrets Manager are collected by own code; EventBridge, Kinesis and MSK moved to `piarun`. **Before:** 479 inherited lines. **After:** none, with the same findings in 178 compared scans and the same permissions.
  In `ScoutSuite/providers/aws/facade` are left: `base.py` (ticket 31), `utils.py` (DigitalOcean uses it) and `sagemaker.py`, which waits with ECS and `secret_detection.py` for a list of secret patterns of our own; no ticket covers that yet.
  Commits `bf2f9fb98` to `3ea42d240`, local `main` only. Open for the owner: X-59 and X-68 to X-70. Rollback: revert the commits that the ticket names, the last one first.
- Push of tickets 27 to 29 with the repairs up to `301856c35` (2026-12-28), [CI run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52405546665): all 6,710 tests passed on Linux
  and Windows, and every other gate, but the Linux check of the inherited lines failed. The commit `4712d6392` had removed 22 inherited lines without an update of the record. Corrected in `b42078bcf`;
  no counting rule and no scanner code changed. The CI run for the push of the correction fails in the same check once, because it compares with the record of `301856c35`.
- [Ticket 30](.scratch/pci-01r/issues/30-aws-preprocessing.md) (2026-12-29): 37 named steps in `piarun` join the AWS services. **Before:** one inherited class with a fixed order, 750 inherited lines, and a missing field ended the scan without a report. **After:** 35 inherited lines (the shell of the provider, until ticket 31);
  a missing input is a gap with the name of the step, and the other steps run. Results of undamaged inventories are the same in 562 joins and 44 scans. **With such a gap every row of the coverage matrix is incomplete**, as every finding already was.
  X-07 is repaired (E-50): a network ACL that denies a part and then opens everything is reported. **Accounts can have more findings.** Same permissions, requests and exit codes.
  Commits `5c7168686` to `b7fcb1480`, local `main` and the branch `ticket-30`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52422893892): every gate passed on Linux and Windows. X-78 is repaired afterwards (E-63, `4c2a16350`): a deleted subnet or security group no longer makes every finding incomplete. Repaired since then by ticket 106: X-59, X-68, X-71 to X-77, X-79 and X-80. Rollback: revert the commits, the last one first.
- [Ticket 106](.scratch/pci-01r/issues/106-aws-correctness-repairs.md) (2026-12-29, E-65): the open [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md) about AWS are repaired: X-05, X-06, X-09, X-11, X-14 to X-16, X-18, X-59, X-65, X-68 to X-77, X-79 and X-80, and X-81, which was found on the way.
  **Before:** a rule for exactly one port was missing in the attack surface, a group could look unused because a service was not read, and a harmless condition made every finding incomplete. **After:** missing data is named where it matters and nowhere else. **Accounts can have more findings and fewer false ones**: the ticket has a table for each rule.
  Same permissions, requests, rule IDs and exit codes. Commits `967409215` to `8284c1b7e`, and `f4971ebfc`. Rollback: revert them, the last one first.
- [Ticket 31](.scratch/pci-01r/issues/31-aws-catalogue-switch.md) (2026-12-29): the scanner gets the AWS services from one [catalogue](piarun/providers/aws/catalogue/__init__.py). **Before:** a service was registered in seven places, with an inherited menu and list of services. **After:** in two, and the menu, the published policy, the preflight and the scope of gaps come from them.
  Same 53 services, 319 operations, policy files, results and 807 requests, and the same speed. A new service needs 12 files without rules. `metadata` in the results has no callbacks any more, which nothing read. PCI-05 has 33 inherited lines left, down from 1,789; 934 of the others belong to the base of all providers and are counted for PCI-11.
  Commits `54561ff88` to `1278cab17`. Rollback: revert them, or install an earlier revision.
- Checks of tickets 106 and 31: [full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52519933362) at `1278cab17`: every gate and all 7,229 tests passed on Linux and Windows. After it only documents changed.
  An [earlier run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52514171951) at `ea522ddac` failed in one test: a synthetic alarm lacked `ActionsEnabled`, which AWS always sends and the repaired rule for X-16 needs. The sample was corrected (`f4971ebfc`).
- The [CI of the push](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52521451036) (`c7bee3014`) failed on Linux in one test: 806 requests in place of 807. The scan had sent all 807; the synthetic account counted without a lock, so two threads could count as one. Shown with 12 scans that were counted both ways.
  The account counts under a lock now, with a test. No scanner code changed. The [next CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52524275292) (`97d6e9bec`) passed on both systems, with 7,230 tests each.
- **PCI-05 is closed** (2026-12-29, E-67): every point of its [acceptance](.scratch/pci-05/spec.md#acceptance-of-the-phase) is met, and the owner accepted the results. The last 33 inherited lines are counted for PCI-11 since 2026-12-29 (E-66), without a replacement: PCI-05 has 0, PCI-11 967, and the total stays 50,600. No real AWS account was scanned. The [full CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52555562487) at `feb7b9a9d` passed on Linux and Windows, with 7,230 tests each. PCI-06 has not started.
- X-17 repaired: if AWS refuses a later page of a list, the pages before it stay in the report. **Such scans can have more findings.** [X-45](docs/pci/PCI-02/DISAGREEMENTS.md) was recorded then and is repaired since 2026-12-28.
- X-44 repaired (E-53): **a scan with only half of an AWS key ends with exit code 101.** Before, it used the default credentials of the computer without a word, so it could scan another account.
- Checks: local only (Windows, Python 3.14.4, botocore 1.43.123). Not run on Linux yet. Rollback: revert; tests and tools only.

## PCI-04 is done: the engine of Scout Suite is gone (2026-12-26)

- Tickets [99](.scratch/pci-01r/issues/99-new-engine-is-the-default.md), [100](.scratch/pci-01r/issues/100-remove-the-old-evaluation.md) and [101](.scratch/pci-01r/issues/101-remove-the-old-rule-loading.md). **Before:** the engine of Scout Suite evaluated the rules, and `--engine piarun` selected the new one. **After:** `piarun` evaluates the rules and the display
  filters of every provider; nine modules of the old engine, the option and the comparison of both engines are gone. Rule files, rule IDs, own rulesets, exceptions, exit codes and permissions are the same. [What users may notice](docs/rule-engine.md).
- Inherited lines: 57,708 to 56,867. PCI-04 has none left; 325 lines of three helper files are now counted for PCI-08 (decision A).
- Found on the way and repaired: `0.0.0.0/0` with its halves was reported three times, a gap without a reason in an old report ended the scan, and a skipped API Gateway, DocumentDB or Step Functions looked unused.
- Checks: 19 synthetic scans and all recorded evidence before and after, [strength of the tests](docs/pci/PCI-04/TEST-STRENGTH.md) on GitHub, about 5,300 tests on Windows, ratchet, boundaries, ledger, inherited lines.
- Commits: `4103175ce` (99), `cf123e36b` (decision A), `ebd854115` (100 and 101), `6fd04219d` (two checks follow the new engine), on the branch `ticket-99`. [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51936424491) at `4d25f185f`: every gate passed on Linux and Windows. The [run before](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51934975023) failed: the time budgets measured nothing, and the attack path check called the engine in the old way
- Rollback: commit `4103175ce` is the last one with both engines. A revert brings inherited lines back and needs an approved entry in `rollbacks`.

## PCI-04: one evidence module for each service (2026-12-26)

- [Ticket 97](.scratch/pci-01r/issues/97-evidence-by-service.md). **Before:** the classifiers of 31 AWS services were in one file of 1,734 lines, and what a finding claims was in lists of names in another. **After:** each service has a module with its policies, claims and report fields, and each of the 128 policies has exactly one owner.
  The old names go on working.
- Affected: AWS only. No rule, outcome, ID, wording, confidence or permission changes, and rule files of users mean the same.
- Checks on Windows: syntax trees before and after, recorded evidence and confidence of every rule, rule cases and reports with both engines, the gate of ticket 95 without Google Cloud, ratchet, boundaries, ledger, inherited lines (57,708), flake8.
- [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51927845016) for `addce3ad4`: passed on Linux and Windows (6,662 tests each). Rollback: revert the commit of one service; the ticket names the limits.

## PCI-04: the new engine gathers the evidence (2026-12-26)

- [Ticket 96](.scratch/pci-01r/issues/96-evidence-walk.md). **Before:** one function of the scanner walked through the resources, chose the classifier, counted and wrote the evidence, for both engines. **After:** with `--engine piarun`, `piarun` walks
  through the typed inventory and counts, and the bridge asks the classifiers. The inherited engine keeps its walk, cut into small functions, until ticket 100. Reports are the same with both engines and without the option.
- Affected: AWS, the only provider with evidence policies. No rule, outcome, ID or permission changes.
- Checks on Windows: recorded evidence of 353 AWS rules and 21 synthetic scans with both engines, default output, the gate of ticket 95 without Google Cloud, rule cases, all test files that use the evidence, ratchet, boundaries, ledger, inherited lines (57,708), flake8. Time and memory for 6,000 resources are as before.
- [Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51923630577) for `b171bccec`: passed on Linux and Windows (6,624 tests each). Rollback: revert the commit; the old walk is still there.

## The CI runs the tests in four processes (2026-12-26)

- **Before:** one pytest process used one of four processors; full runs took 7 to 10.7 minutes. **After:** four processes, and the longest gates start first: 4.8 to 7.9 minutes in the first five green runs, with 63 to 161 more tests. Windows decides the time, and its runners vary. No test, gate or guard was removed, and there is no new dependency.
  The gate proves that every collected test ran exactly once ([how](tests/README.md)). All providers are affected alike; no permissions change.
- Repaired in the gate of ticket 95: it failed on Linux, because rule files with capital letters in their names have another order there. The list of differences is unchanged.
- The time budgets of the reports share the runner with the tests. They held; the smallest margin was 2.7 times (the new engine with 6,000 resources: 6.6 of 18 seconds).
- Checks: [full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51916678898) for `e4186874c` (6,466 tests on Linux and Windows). It is also the first full run of ticket 95.
- Rollback: revert the commits. Without `--shard`, pytest runs as before.

## PCI-04: both engines are compared (2026-12-26)

- [Ticket 95](.scratch/pci-01r/issues/95-compare-both-engines.md). **Before:** 158 rule cases and 19 scans compared the engines. **After:** a gate compares all 769 rule files of the seven providers, with data for both answers of nearly every condition.
  802 of 840 rules with their arguments are decided alike in both directions.
- Of [17 reasons for differences](docs/pci/PCI-04/ENGINE-DIFFERENCES.md) the owner approved 11, and 6 are repaired in rule files and rulesets (E-44 to E-46). No difference is open.
- **The repairs also change scans without the option:** Kubernetes network policies that limit ports or pods are no longer reported as unrestricted, and the optional Azure ruleset `cis-1.2.0` evaluates eight more entries, and the optional Google Cloud ruleset `cis-1.1.0` two more checks (weak DNSSEC keys). The IDs, items and exceptions of the other repaired rules are the same.
- Repaired in the new engine and the bridge: a principal of a wrong type looked secure, and a strange name of a Region ended the scan. No provider needs more permissions.
- Checks: targeted tests, ratchet, boundaries, ledger, inherited lines (57,708), flake8; 600 repeated scans on GitHub. The Offline CI for `bf0991005` passed on Windows and failed on Linux, in this gate only, because the generated data depended on the order of file names; repaired. The [full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51919006359) for `2928beb17`, with all repairs, passed on Linux and Windows (6,564 tests). Rollback: revert the commits.

## PCI-04: the new engine can be selected (2026-12-26)

- [Ticket 94](.scratch/pci-01r/issues/94-bridge-and-package.md), part 2. **Before:** the scanner could not use the new engine. **After:** `--engine piarun` evaluates the rules with it. Without the option, results, exit codes
  and files are the same. All providers have the option; no provider needs more permissions.
- Both engines leave the same results for 19 synthetic scans and two profiles. Errors and missing inventories that the inherited engine loses (X-30, X-33) make the findings incomplete with the new one.
- For the owner: X-35 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), `versions` in the ruleset `detailed.json`.
- Checks: [full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51878750192) for `e89129cb5` (6,403 tests on Linux and Windows, with the installed wheel and source distribution). Inherited lines 57,751 (before 57,791).
  Not tested: real accounts, and providers other than AWS, Azure and Google Cloud with data. Rollback: revert the commit, or leave out the option.

## Google Cloud without projects is a gap (2026-12-26)

- [Ticket 103](.scratch/pci-01r/issues/103-d27-no-projects-is-a-gap.md) (X-34, E-43): when Google cannot list the projects at the moment, the report is incomplete and the exit code 200. Before, it was
  complete with exit code 0. One narrow repair in the frozen provider; AWS and Azure are not affected.
- Checks before the push: 28 tests of collection gaps, ratchet, inherited lines (57,791), links. The full Offline CI runs on the pushed commit. Rollback: revert the commit.

## PCI-04: settings, operators, rule files and engine (2026-12-26)

- **Before:** `piarun` had a model and contracts, and no way to judge anything. **After:** it reads all 769 rule files and their rulesets, and judges collected data (tickets [90](.scratch/pci-01r/issues/90-service-settings-in-the-model.md) to [93](.scratch/pci-01r/issues/93-engine.md)). The scanner does not use it yet.
- A missing value, a wrong type, an unreadable rule or an error is unknown, and never a clean result. No provider needs more permissions.
- Both engines answer the 158 rule cases. One difference is named, for the root user in `iam-unused-credentials-not-disabled`. The budgets now also fail if the new engine is slower than the inherited one.
- Written in a session that opened no inherited code. Commits `1976e6ec4` to `24efefb44`. Full Offline CI for `761bbe359` (6,320 tests on Linux and Windows). Test strength on GitHub: 410 of 443 faults noticed; 19 of the others led to better tests or simpler code (`47c1217af`), 13 change no answer, one is out of reach of the tool. Rollback: revert the commits, nothing uses this code.

## PCI-04: preparation of the bridge between both engines (2026-12-26)

- [Ticket 94](.scratch/pci-01r/issues/94-bridge-and-package.md), part 1. **Before:** `piarun` was not in the wheel. **After:** it is in the wheel, the source distribution and the container, and the
  check of installed packages covers it. No scan uses it; scan results, options, permissions and exit codes are the same.
- 19 synthetic scans hold today's output, so that every change without the option `--engine` is noticed. 25 kinds of collection gaps are listed, 22 of them with a new synthetic sample or more.
- Found: X-33 and X-34 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md). X-34 is a false clean report of Google Cloud and waits for the owner. The container build copied `NOTICE.md`, which `.dockerignore` held back, so it could not work; repaired by reading only.
- Not done: the bridge and the option, which wait for the engine (ticket 93). The container was not built. Rollback: revert the commit.

## PCI-04 started: the meaning of rule files (2026-12-26)

- The owner accepted PCI-03 and the [plan for PCI-04](.scratch/pci-04/spec.md) (E-38 to E-41).
- [Ticket 89](.scratch/pci-01r/issues/89-meaning-of-rule-files.md): [RULE-FORMAT.md](docs/pci/RULE-FORMAT.md) and 348 cases that both engines can run. No change of the product.
- Nine new [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md), X-24 to X-32. X-31 and X-32 were false clean results of level "danger"; [ticket 102](.scratch/pci-01r/issues/102-d26-other-forms-of-a-policy.md) repaired them on the same day (E-42) and corrects their extent: managed policies only, and only in some situations.
- Checks: full Offline CI for `86ff85133` (4,703 tests on Linux and Windows); test strength on GitHub for `f8813eda1`. Rollback: revert the commits.

## PCI-03: inherited lines only go down, acceptance of the phase (2026-12-25)

- [Ticket 78](.scratch/pci-01r/issues/78-inherited-lines-go-down.md): CI fails when inherited lines come back, and asks to record a lower number. No change of the product.
- All tickets of PCI-03 are done. [Acceptance](docs/pci/PCI-03/ACCEPTANCE.md): provisionally accepted by the owner. The [verification](docs/pci/PCI-03/VERIFICATION.md) found and repaired defects of the new check and corrects its numbers: 58,107 audited, 57,871 after a change of the method that replaced no code, 57,802 now. Offline CI and targeted checks passed for `4d3166047`. Final acceptance is the owner's.
- [Plan for PCI-04](.scratch/pci-04/spec.md), tickets 89 to 101, for the owner's review. No implementation has started. Rollback: revert the commits.

## PCI-03: model, contracts of the parts, mapping to schema 1 (2026-12-25)

- **Before:** `piarun` had rules but no code. **After:** a typed model in which nothing is secure without evidence (ticket 80, `9bc0384f1`), contracts of provider, rule, engine and report with reusable
  test suites (ticket 81, `ddb44e4a4`), and results schema 1 to the model and back (ticket 82, `2e8f55f99`).
- 25 synthetic reports of AWS, Azure and Google Cloud, with exceptions and after `--update`, go there and back without a difference in both formats. Today's reader reads what `piarun` writes.
- Files are untrusted: limits for size (1 GiB) and depth (100 levels), wrong types name the field, no code, view or computed column of a file is run. A file above a limit is refused and never cut.
- No change of the product, its permissions or the wheel. Nothing in the product imports `piarun`. New terms in the [glossary](GLOSSARY.md): place, inventory, finding status, item key.
- Provenance: written by a session that opened no inherited file and no inherited test. It saw log lines of synthetic scans and, by accident, three import lines in a traceback; see `docs/pci/ledger/pci03-*.json`.
- Checks, Python 3.14 on Windows with the locked dependencies: 341 new tests, and the tests of harness, schema, comparison, history, ledger, boundaries and ratchet; `tools/architecture_ratchet.py` without an
  exception, `tools/pci_boundaries.py`, `tools/pci_ledger.py`, flake8. The full CI passed on `3bc13c1c3` (run 51838572759, Linux and Windows, 4,001 tests each).
- Limits: settings of a service or Region without a resource, such as the password policy, are carried and not yet in the inventory. The contracts were tried with fakes only.
- Rollback: revert the commits, the last one first. Nothing depends on them.

## Repair: split address ranges in the inherited rules (2026-12-25)

- D-25, [ticket 88](.scratch/pci-01r/issues/88-d25-split-ranges-in-inherited-rules.md), by the owner's decision (E-32). The four rules for ports that are open to all, and the ones for RDS and Redshift security groups, compared one range at a
  time with `0.0.0.0/0`. Now `0.0.0.0/1` and `128.0.0.0/1` together count too. The new operator `openToEveryoneWith` asks whether a range is needed to let everyone in, so each needed range is one flagged item.
- **Scan results change** for these six rules, up to level "danger"; the Redshift rule also flags `::/0`. Item paths, rule names, exceptions and the results of the other five rules for `0.0.0.0/0` and `::/0` are the same.
- Follow-up: the remediation texts of five of these rules name split ranges too, and say to replace every flagged range.
  The rationale texts of four rules from ticket 87 name split ranges too. Text only, no other result.
- Only the ranges of one port entry, or of one database security group, add up. No new permission. The baseline of the ratchet only went down.
- Checks, Windows with Python 3.14: 75 of 178 new tests failed before; 2,385 targeted tests pass, one about symbolic links cannot run on this laptop (missing Windows right, the same before); ratchet, boundaries, ledger, flake8. **Not run here:** the full CI, which runs after the push.
- Cost: 6,000 ranges in 100 security groups take about 6 instead of 3 seconds in the ten rules for known ports. Rollback: revert the commit.

## Repair: broad reads of S3 and split address ranges (2026-12-25)

- D-23, [ticket 86](.scratch/pci-01r/issues/86-d23-broad-reads-of-s3.md): the rule for roles with broad S3 reading rights compares patterns as IAM does. `s3:G*` is flagged, `s3:GetBucketLocation` is not. 17 of 50 tests failed before.
- D-24, [ticket 87](.scratch/pci-01r/issues/87-d24-split-address-ranges.md): `0.0.0.0/1` and `128.0.0.0/1` together are the whole internet, also across security groups. Five rules: direct HTTPS, load balancers without a WAF,
  ways around a WAF, unlimited egress, public EKS API. 25 of 54 tests failed before.
- **Scan results change** for these six rules; only a new scan shows it. No new permission. The baseline of the ratchet only went down.
- Checks: 2,335 targeted tests on Windows with Python 3.14. **Not run:** the full CI. X-23, the same gap in inherited rules, was repaired later. Rollback: revert the commit.

## Repair: public policies with a condition (2026-12-25)

- D-21, [ticket 84](.scratch/pci-01r/issues/84-d21-public-policy-with-a-conditional-deny.md), by the owner's decision. An OpenSearch domain or an API that lets everyone in counted as restricted as soon as its
  policy had a Deny with a condition, such as the usual one for calls without TLS.
- **Scan results change:** `opensearch-domain-open-to-everyone` (danger) and `apigateway-api-without-authorization` (warning) can report more. A Deny that cannot be judged now gives "unknown".
  Saved reports keep their old status; only a new scan shows the difference. No new permission.
- 27 of the 38 new tests failed before. One older test expected the wrong result and was corrected.
- D-22, [ticket 85](.scratch/pci-01r/issues/85-d22-public-policy-with-a-condition.md): the same for an Allow with a condition that limits nobody, such as "only with TLS" or a very wide address range. 10 of 49 tests failed before.
  Conditions on the time or on multi-factor sign-in do not count as a limit, so such a policy is flagged.
- CI on `3fe91b32c` (run 51838805585): 4,012 tests passed on Linux and on Windows, but the browser check `report_e2e` failed on Linux with "focus is lost when the dialog closes". The report was not at fault:
  the check looked for the focus before the backdrop had faded out, and focus returns only then. A slower fade reproduces the failure. `tools/verify_report_design.py` now waits for the end of closing, and
  still fails if focus does not return. No CI has run with this correction yet.
- Rollback: revert the commits.

## PCI-03: review of the local modules (2026-12-25)

- Ticket 83: 50 local modules without inherited imports have a [result with a reason](docs/pci/PCI-03/LOCAL-MODULES.md): 4 keep, 30 keep after changes, 3 write anew, 13 retire (package files).
- Found while reading: X-19 to X-21 in the [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md). X-19 can hide an open OpenSearch domain; repaired since.
- No change of the product. One test was added. Rollback: revert the commit.

## CI and installer use Python 3.14 only (2026-12-25)

- [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51828696058) passed for `f741b24d5` in both jobs with 3,620 tests, with the wheel installation on Windows.
- Owner's decision: no tests with Python 3.11. The offline CI has two jobs instead of four: Ubuntu and Windows, both with 3.14.
- No gate is lost. The installation of the real wheel ran in the Windows 3.11 job only and now runs with 3.14. The browser check of the report has no exception for Windows any more.
- `scripts/install-fork.ps1` installs with Python 3.14, so that the installed scanner has the tested runtime. Existing installs stay as they are.
- `requires-python` is still `>=3.11`, but 3.11 to 3.13 are untested. **Open:** the Docker files still use `python:3.11` with `constraints/combined-py311.txt`; images are not built or
  published. The other `py311` files in `constraints/` have no user any more and stay until Docker is decided.
- Rollback: revert the commit.

## PCI-03 started: ratchet, boundaries, specification (2026-12-25)

- **Architecture ratchet** (tickets 71 and 72, commit `5940ff684`): new code keeps the limits of `AGENTS.md`, old code does not get worse. Part of the lint gate in every CI job, which
  also compares the baseline with the one of the previous commit. [Description](docs/architecture-ratchet.md). First baseline: 1,002 values above a limit in 1,275 files. No exception.
- **Import boundaries** (ticket 77): the coming package `piarun` cannot import inherited code; `tools/pci_boundaries.py`, checked by the tests.
- **Decision records** in [docs/adr](docs/adr/0001-separate-package-with-a-bridge.md) and the [specification of PCI-03](.scratch/pci-03/spec.md) with tickets 77 to 83.
- [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51826797310) passed for `7666e0636`: 3,620 tests in each of four jobs; the same baseline with Python 3.11 and
  3.14 on both systems.
- No change of the product: scans, reports and the wheel are as before. `piarun` has no code yet. Tickets 78 and 80 to 83 are open.
- Tried by hand with real Git in a copy: renamed file, grown file, changed limits, checkout without the earlier commit. Each failed or passed as it should.
- Rollback: revert the commits. Nothing depends on them.

## PCI-02A addition: three rules of level "danger" (2026-12-25)

- **Repaired by the owner's decision:** D-18 secrets with a prefixed name (`DB_PASSWORD=`), D-19 old TLS policies of Classic Load Balancers, D-20 public S3 bucket policies with a condition that
  limits nobody. Tickets [74](.scratch/pci-01r/issues/74-d18-secrets-with-a-prefix.md) to [76](.scratch/pci-01r/issues/76-d20-public-statements-with-a-condition.md).
- D-19 was larger than recorded: predefined AWS policies, the usual case, were never flagged, and a policy name was read in one Region only.
- **Visible to users:** more findings of level "danger" in AWS reports, without a change in the account. Rule IDs, permissions and flags are unchanged. Results have the new fields
  `load_balancers` and `reference_policy_name`.
- Checks: failing on the former code, passing now: 16 of 31 tests and 4 contract cases. All 166 flagged findings of the synthetic accounts were opened in a browser. No size limit is broken or worse. The
  [offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51823825660) passed for `26aaab980`: 3,544 tests in each of four jobs.
- Rollback: revert the commit. 15 [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md) stay open.

## PCI-02 and PCI-02A: safety net and repaired defects (2026-12-25)

- **Repaired, all providers:** missing, refused or unusable data is "incomplete" and no longer "passed" or flagged; `--update` and `--local` keep the gaps of a saved report; report files are written
  completely or not at all (exit code 109); items of lists are followed by content; reports with thousands of resources open. 17 defects, D-01 to D-17:
  [acceptance of PCI-02A](docs/pci/PCI-02A/ACCEPTANCE.md).
- **New tests** in `tests/contract`: 158 AWS rules against a synthetic account, written from the documentation of AWS; every used API operation refused once; order; old reports; budgets with a
  new CI gate `report_budgets` on Linux. [Acceptance of PCI-02](docs/pci/PCI-02/ACCEPTANCE.md).
- **Not repaired:** 17 [disagreements](docs/pci/PCI-02/DISAGREEMENTS.md) between rules and documentation. Three were repaired afterwards, see above.
- **Notices:** license texts and notices in every report, restored BSD notice for `docker/`, [CHANGES.md](CHANGES.md).
- **Visible to users:** more "incomplete", above all for Azure and Google Cloud. Permissions, rule IDs, flags and results schema 1 are unchanged; some fields were added.
- **Proposed:** an automated [architecture ratchet](docs/pci/PCI-02/ARCHITECTURE-RATCHET.md), tickets 71 to 73. There is no such gate yet.
- Integrated in `main` from `5152da530` to `09951db7a`, documents after it. Checks: [offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51817497887), 3,474 tests in each of four jobs, and advisories passed. PCI-03 has not started.
- Rollback: revert the commits of a ticket. Old reports stay readable.

## PCI-01R: roadmap review and reconciliation (2026-12-25)

- Documents, planning and two audit tools only. No scanner code, rule, test, gate, license or provider changed. PCI-02 has not started.
- Figures were measured again without excluded paths and now come from one file. Inherited production lines: 58,086 of 94,257 (62%); the first count was 57,655 (61%). Every
  change is explained in the [reconciliation](docs/pci/PCI-01/PCI-01R-RECONCILIATION.md).
- The [roadmap](docs/pci/PCI-01/PCI-01-ROADMAP.md) starts with minimum provenance governance, adds PCI-02A for confirmed defects and an AWS Independence Gate, keeps results
  schema 1 and rule IDs stable, and splits the large phases into [61 proposed tickets](.scratch/pci-01r/spec.md#tickets).
- The [licence assessment](docs/pci/PCI-01/PCI-01-LICENCE-ASSESSMENT.md) uses the full judgment C-406/10 and the Polish act, and separates distribution today from later autonomy.
- Waiting for the owner: [approvals](docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed) and the [PCI-02 proposal](.scratch/pci-02/spec.md).
- Rollback: revert the commit.

## PCI-01: provenance and architecture audit (2026-12-25)

Figures in this entry are from the first count; the entry above has the reconciled ones.


- Analysis only: no scanner code, rule, test or gate changed. Audited commit `f8b62485e`, reference Scout Suite `7909f2fc6`.
- 61% of the production lines still come from Scout Suite; more than half of these belong to providers other than AWS.
- Synthetic tests confirmed five ways to lose or misjudge results in inherited code. They are recorded, not fixed.
- The roadmap PCI-02 to PCI-12 follows the [programme charter](.scratch/pci-programme/spec.md). It waits for the owner's review.
- Start with the [summary](docs/pci/PCI-01/PCI-01-EXECUTIVE-SUMMARY.md); checks and limits are in the
  [acceptance report](docs/pci/PCI-01/PCI-01-ACCEPTANCE-REPORT.md). `tools/pci_provenance.py` repeats the measurement.
- Rollback: revert the commit.

## Design of the HTML report (2026-12-25)

- Before: Scout Suite's layout with a top menu. After: the design language of Piarun Security Report, with a sidebar, dashboard cards, status
  words and one token file for both themes. Specification, parity matrix and limits: [DESIGN_SYSTEM.md](docs/design/DESIGN_SYSTEM.md).
- Presentation only. No collector, rule, permission, result format, link or export changed. All providers use the shared templates.
- The same synthetic AWS scan was rendered before and after: 80 views, filters and exports have the same content, and the stored results are equal.
- Checks on Windows with Python 3.14: the report, sanitizer and provider-preservation tests, the browser, template and SQLite viewer gates. One
  symlink test and two parameters of a JSON limit test fail on this computer, and fail the same way without this change. The full CI has not run.
- Rollback: revert the commits of the branch `feat/design-unification`. Old reports keep the files that they were created with.

## Specs, tickets and glossary (2026-12-25)

New specs and tickets are kept in `.scratch/`; see [issue-tracker.md](docs/agents/issue-tracker.md). [GLOSSARY.md](GLOSSARY.md) defines the
project's terms. Existing code, screens and documents were not renamed to match it.

## Product name (2026-12-25)

- Before: the command line, exports, cloud API user agents and parts of the documentation said Scout Suite. After: Piarun Cloud Security.
  [NOTICE.md](NOTICE.md) lists where the original names remain and why; `tests/test_product_identity.py` checks it.
- **Visible to others:** the user agent in cloud logs is now `Piarun Cloud Security/<version>` with this repository's address. Adjust log
  filters and detection exceptions that look for `Scout Suite`.
- **Exports:** the tool name in SARIF, OCSF and the Security Hub export changed. A system that groups results by tool name shows them as a
  new tool. Finding fingerprints are unchanged.
- Not changed: package, commands, file names, configuration keys, rule IDs, schema and signature identifiers. Old reports still open.
- Removed `docker/tag.sh`, which pushed images to Docker Hub accounts of other people.
- Azure and GCP ruleset descriptions keep the old wording, because their files are frozen until the deferred migration.

## Independent repository (2026-12-25)

- Before: a fork of `nccgroup/ScoutSuite` with the default branch `master`. After: a standalone repository with the default branch `main` and
  the product name Piarun Cloud Security. The Python package, the `scout` commands, configuration keys, rule IDs and report paths are
  unchanged.
- `scripts/install-fork.ps1` builds only from the new repository. `select-scanner.ps1` and `invoke-selected-scout.ps1` also accept installs
  that were made from the former one, for rollback.
- CI runs for pull requests and for pushes to `main`, no longer for every branch. A newer push does not cancel a running check on `main`.
- Known exception: the browser end-to-end gate is skipped on Windows with Python 3.11 only, because Chrome and Edge refused automation on
  that runner. All other jobs enforce it.

## Cognito and DocumentDB (2026-12-25)

- Before: only optional private modules, so a normal scan did not mention these services. After: both are in the default scan, with 13 rules,
  seven new IAM actions and four report pages. Specification: [P6E_COGNITO_DOCUMENTDB.md](docs/modernization/P6E_COGNITO_DOCUMENTDB.md).
- Settings of Cognito app clients are not assessed, because AWS returns them only together with the client secret.
- A scanning role needs both updated policy files. Until then the new services appear as incomplete.
- Checks: 1108 related tests on Python 3.11, 383 on 3.14, P5 and P3-C gates, the linter, and the four pages rendered with hostile sample
  values. The full CI has not run on this change. Not tried against a live account.

## State of the scanner

- AWS is developed actively. The last services added are API Gateway, OpenSearch, Step Functions, EventBridge, Kinesis, MSK,
  SageMaker, Cognito and DocumentDB. They were tested offline only, not against a live account.
- Azure and Google Cloud are kept working; updates are deferred.
- Open work is in the [improvement plan](docs/modernization/IMPROVEMENT_PLAN_2026-12.md).


## PCI-10A split-ticket execution plan (2026-12-29)

The owner-approved planning decomposition is recorded in the [16-ticket execution plan](.scratch/pci-10a/execution-plan.md). Ticket 58 is the parent; the split fulfils the pre-implementation decomposition requirement. Implementation has not started. E-64 isolation, ticket 49 integration gate and separate owner switch approval remain unchanged.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
