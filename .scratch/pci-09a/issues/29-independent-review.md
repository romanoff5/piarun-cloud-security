# 29 — Independent Azure review

Status: needs-triage
Isolated status: source and behavior review accepted by the owner at `9b8307c67`. The completion work was [reviewed](#review-of-the-completion-work-2027-01-01) on 2027-01-01. Source-integration gates remain open before merging inactive source into `main` (2027-01-02 owner decision); artifact acceptance and production activation wait for tickets 28, 48 and 49.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [26](26-engine-evidence.md), [27](27-cli-report-compatibility.md), [28](28-package-boundaries.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated source review was completed under PCI-09A-01; inactive source integration follows the 2027-01-02 owner decision gates, and production activation remains gated by ticket 49.

## Scope

Have a reviewer compare requirement provenance, behavior and installed artifacts. Record findings by path/rule/service, incidents of mixed authorship, and open compatibility and coverage limits.

## Evidence and tests

Check no copied protected expression, dangerous reads, uncontrolled permissions or false secure results. Run guarded regressions, cross-provider tests, architecture ratchet and planted inherited-asset detection for Azure prototype.

## Acceptance

Reviewer records package-specific pass/fail, evidence and unresolved items. Technical independence claim applies only to positively reviewed artifacts; no licensing autonomy decision.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Source and behavior verdict (2027-01-01)

A separate Codex session with no edits checked `266cc9af2`, the Azure-specific merge delta in `e89beee70`, the unreconciled
bridge/test provenance, historical IDs and declared collector gaps. It reused the accepted foundation, collector, rule, vault
and report reviews. The 77 targeted baseline tests passed. It found one residual secret-filter defect in replacement code.
After the primary session repaired the recognized credential labels, the reviewer reran five focused checks and passed the fix.
It found no separate regression in the scoped merge/read-path and provenance review. See the [tag repair evidence](../report-review.md#independent-tag-review-2027-01-01).

The reviewer independently confirmed 81 historical IDs, 64 distinct modern IDs, 28 opt-in baseline rules and 22 declared
collector gaps. The [coverage](../coverage.md), [gap evidence](../collector-review.md#declared-gap-dispositions-2027-01-01) and
[provenance](../provenance.md) record remaining decisions and legacy dependencies.

## Local validation

Windows Python 3.14.4, pytest 9.0.3 and mccabe 0.7.0. Targeted runs used the repository credential and network guard.
The baseline review passed 77 tests and the independent repair check passed five. The primary validation ran these commands:

- `python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_pci09a_azure_bridge_differences.py tests/test_pci09a_azure_bridge_parity.py tests/contract/test_azure_tags.py tests/contract/test_azure_report_integrity.py`
  passed 59 tests after correcting the synthetic Blob service singleton response.
- `python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_packaging.py::test_requirement_syntax_and_default_install_contract tests/test_packaging.py::test_both_packages_are_shipped_completely`
  passed two source packaging checks.
- `python -B tools/architecture_ratchet.py check --base HEAD`, `python -B tools/pci_boundaries.py`,
  `python -B -W ignore tools/pci_inherited_lines.py compare --base HEAD`, `python -B tools/pci_ledger.py` and
  `git diff --check` passed. The added links, exact historical ID set and declared-gap inventory were validated.

The existing dateutil deprecation and Windows pytest teardown message remain. Full and cross-provider CI checks are pending.

## Owner acceptance and closure (2027-01-01)

The owner accepted the independent source and behavior review of `9b8307c67` within the documented isolated scope.
The existing foundation, collector, rule, bridge and reporting verdicts stand. The closure checked the exact 64-rule
catalogue, 81 historical dispositions, 36 policy activations and all 22 declared gaps. See the [policy inventory](../coverage.md#rule-inventory-and-policy-activation)
and [collector verification](../collector-review.md#closure-verification). Isolated development is closed.

## Review of the completion work (2027-01-01)

A separate agent of the same model, without a part in the code, reviewed the change from `e944ee6da` to `1b79424d0` without what came from `main`. This is no
human review. Its verdict: accept with fixes. It found no crash, no exposed secret, no HTML injection and no difference between a run and its replay, and
confirmed that no file of `piarun/rules` changed. Its eight findings are repaired in `c3ca44360`; some rows have two of them:

| Finding | Repair |
| --- | --- |
| **Medium:** a named object of a subscription or service that was not assessed disappeared without a word | It is a gap of its rules, with a warning |
| **Medium:** a custom role was looked for in one subscription only | In every assessed one, by its GUID |
| **Medium:** with `--force`, a missing object kept an old report as if reads had failed | It does not count as a failed read |
| **Low:** capital letters in an answer of Graph could hide a policy | The check compares as the rules do, so this is a gap |
| **Low:** a replay kept the gaps of the earlier profile | They are worked out again for the present one |
| **Low:** the guide did not say what eligible assignments need, and three sentences were wrong | Corrected |
| **Low:** lines over 127 characters | Wrapped |

The same agent checked the repairs. It closed them and found one new defect in them, **High**: with a missing object beside a clean rule of the same service, the
run ended with 104 and wrote nothing. `7b4552962` repairs it, with a test that fails without the repair. The final verdict is **accept**, after a matrix of 56
combinations of services, tenants and missing objects, each with a replay. The agent did not measure complexity, could not repeat the comparison with the
documentation of Microsoft offline, and did not review the merges of `main`.

## 2027-01-02 review scope for source integration

See [source-integration-readiness.md](../source-integration-readiness.md#independent-review-scope-for-the-owner). Accepted Codex review covers `e8628361d..9b8307c67`. Completion work `9b8307c67..7b4552962` (12 files, +467/-55) was reviewed by a separate same-model agent (not human review). Merge deltas `06b0ccd4c`, `90fa2457b` and `9a123beee` (`7b4552962..5dd5a4f10`, docs and `origin/main` updates only; zero Azure code changes) have not been independently reviewed.

## Installed artifact verdict

Artifact acceptance remains blocked. [Ticket 28](28-package-boundaries.md#installed-azure-only-prototype-evidence) records the verified isolated prototype, independent source verdict, current combined package contract and
the dependency on [ticket 48](../../pci-01r/issues/48-two-distributions.md). Installed dependency/notice inventories, clean
install/upgrade/rollback, installed offline smoke, planted inherited-asset detection, AWS-only artifact absence proof and
cross-provider CI remain unverified. Source review does not satisfy those artifact checks. Under the 2027-01-02 owner decision,
inactive source integration into `main` requires its applicable source-integration, provenance, licence, full-CI and AWS-only
artifact-exclusion gates; ticket 49 still gates AWS-only artifact acceptance, supported-distribution inclusion, production
activation and any default switch.
