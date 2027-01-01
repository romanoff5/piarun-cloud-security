# 30 — Integrate the Azure opt-in adapter

Status: needs-triage
Isolated status: separated into (A) inactive source integration and (B) production activation / opt-in inclusion under the 2027-01-02 owner decision. Reconciled with `origin/main` at `6fa6506cf` in merge commit `9a123beeee9ea155b08e91ebe6adfb1feb135025` (previous reconciliation was `10e2a9d1c`). Historical full [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53157543554) passed on `eaf8d0bf4`; full CI must run again on the synchronised integration candidate before merging into `main` (not run for the 2027-01-02 sync).
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [29](29-independent-review.md) and source-integration gates for (A) inactive source integration; [AWS independence gate](../../pci-01r/issues/49-aws-gate.md), [48](../../pci-01r/issues/48-two-distributions.md) and artifact acceptance for (B) production activation and supported-distribution inclusion.
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Under the 2027-01-02 owner decision, (A) inactive source integration is separated from (B) production activation. Ticket 49 remains mandatory for (B) and AWS-only artifact acceptance; it is no longer a blanket blocker for (A).

## Scope

Split into two distinct milestones without renumbering this ticket:

- **A. Inactive source integration into `main`:** independent Azure source may merge into `main` in reversible commits only after source-integration, shared-contract, security, architecture, provenance, dependency, licence compatibility, full offline/cross-provider CI and AWS-only artifact-exclusion gates pass. No provider registration, default change, advertised support or production activation.
- **B. Production activation / supported-distribution inclusion:** after AWS gate 49 and ticket 48 packaging pass, reconcile shared registration and opt-in activation under applicable provider-specific acceptance and owner approval.

## Evidence and tests

Verify AWS and KSPM workstreams have independent artifacts and preserve their branch boundaries. Test compatibility installed wheel and captured reports. Record commit SHAs, gates and rollback drill.

## Acceptance

Owner-approved integration demonstrates stable legacy default, opt-in adapter seam, cross-provider preservation and AWS-only artifact isolation from a clean recorded commit.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Integration checklist

### A. Inactive source integration (2027-01-02 owner decision)

- [x] [28 — Isolated prototype](28-package-boundaries.md#installed-azure-only-prototype-evidence). Verify wheel/sdist payloads,
  clean offline installation and package upgrade/rollback, cross-version report replay and installed dependency/notice inventory.
- [x] Reconcile shared contracts, architecture ratchet, import boundaries, provenance ledger and inherited-line accounting on `5dd5a4f10` (see [source-integration-readiness.md](../source-integration-readiness.md); re-run after future changes).
- [ ] Resolve licence compatibility (`L-04`: `GPL-2.0-only` vs direct `aiohttp` `Apache-2.0 AND MIT`, `yarl` `Apache-2.0`, 5 transitive `Apache-2.0` packages and `certifi` `MPL-2.0`). Dependency inventory recorded in [source-integration-readiness.md](../source-integration-readiness.md#dependency-and-licence-inventory-independent-azure-route).
- [ ] Prove before merging into `main` that AWS-only wheel, sdist and image exclude inactive Azure source, SDKs (including transitive dependencies), assets, plugins, entry points and registration (BLOCKED by ticket 48 packaging split, `tests/test_packaging.py` / `tools/verify_distribution.py` full-tree assertions, missing local `build`/`wheel`, and Docker daemon not running).
- [ ] Complete independent review of the integration candidate delta (`9b8307c67..7b4552962` if cross-model/human review required, plus unreviewed `main` merges `7b4552962..5dd5a4f10`).
- [ ] Run full offline/cross-provider CI on the exact integration candidate SHA (historical run `53157543554` on `eaf8d0bf4` does not cover `5dd5a4f10`; intentionally not triggered while the blockers above prevent merging).
- [ ] Integrate inactive source into `main` in reversible commits with exact SHAs recorded; no provider activation, advertised support or default change.

### B. Production activation and supported-distribution inclusion

- [ ] [48 — Distribution profiles](../../pci-01r/issues/48-two-distributions.md) after tickets 46 and 47. Identify a clean source
  SHA and one version for the single independent distribution. Record wheel, sdist and image manifests and checksums, and
  the package and dependency boundaries for the Azure candidate.
- [ ] [49 — AWS independence gate](../../pci-01r/issues/49-aws-gate.md). Run on a clean recorded `main` SHA (which may contain inactive source provided strict artifact exclusion is demonstrated).
  Demonstrate Azure package/SDK/Graph, plugin, entry-point and data absence for the AWS-only wheel, sdist, image and reports.
  Detect renamed/reformatted planted inherited files in each artifact and run the synthetic scan without ScoutSuite installed.
  Record signed per-artifact verdicts.
- [ ] [28 — Installed Azure artifact](28-package-boundaries.md). Verify supported clean Python 3.14 installs of the approved
  profiles, together where supported, upgrade and rollback. Record `pip check`, resolved dependencies, license and notice
  inventory, entry points, credential-free imports, offline synthetic scan/replay, and report and exception compatibility.
- [ ] [29 — Artifact review](29-independent-review.md) and [53 — Parent acceptance](../../pci-01r/issues/53-azure-rules.md).
  Review the actual installed artifacts, verify planted inherited-asset detection and finalize outstanding historical
  dispositions and profile limits. Preserve the accepted source verdict. Run the required cross-provider and full CI after
  authorization. Record findings, approvals, commands, SHAs, limitations and the rollback drill.
- [ ] Obtain explicit authorization for opt-in activation and supported-distribution inclusion after ticket 49 and the artifact gates pass. Verify the legacy default
  and compatibility route, the opt-in Azure entry point and cross-provider preservation. Repeat artifact, dependency, SBOM, provenance and regression checks after activation and for the combined distribution. The separate default-switch decision remains
  in [ticket 31](31-controlled-switch.md).
