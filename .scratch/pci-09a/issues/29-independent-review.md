# 29 — Independent Azure review

Status: needs-triage
Isolated status: independent source and behavior review accepted by the owner at `9b8307c67`. The ticket 28 prototype source review passed. Formal artifact acceptance remains pending tickets 28, 48 and 49.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [26](26-engine-evidence.md), [27](27-cli-report-compatibility.md), [28](28-package-boundaries.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. Isolated implementation before ticket 49 requires the proposed exception and explicit assignment.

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

## Installed artifact verdict

Artifact acceptance remains blocked. [Ticket 28](28-package-boundaries.md#installed-azure-only-prototype-evidence) records the verified isolated prototype, independent source verdict, current combined package contract and
the dependency on [ticket 48](../../pci-01r/issues/48-two-distributions.md). Installed dependency/notice inventories, clean
install/upgrade/rollback, installed offline smoke, planted inherited-asset detection, AWS-only artifact absence proof and
cross-provider CI remain unverified. Source review does not satisfy those artifact checks. Ticket 49 still gates formal
acceptance, integration and any default switch.
