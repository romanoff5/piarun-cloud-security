# 30 — Integrate the Azure opt-in adapter

Status: needs-triage
Isolated status: blocked by ticket 49, then by the artifact checks of ticket 28. Reconciled with `origin/main` at `10e2a9d1c`. The full [Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53157543554) passed on `eaf8d0bf4`; it has to run again on the commit that is integrated.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [29](29-independent-review.md), [AWS independence gate](../../pci-01r/issues/49-aws-gate.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Formally gated by ticket 49. Requires normal shared integration and applicable owner acceptance.

## Scope

After AWS gate 49 and ticket 48 packaging, reconcile shared integration through approved scoped changes. Integrate opt-in Azure in main only when all relevant parents and independent offline gates pass.

## Evidence and tests

Verify AWS and KSPM workstreams have independent artifacts and preserve their branch boundaries. Test compatibility installed wheel and captured reports. Record commit SHAs, gates and rollback drill.

## Acceptance

Owner-approved integration demonstrates stable legacy default, opt-in adapter seam, cross-provider preservation and AWS-only artifact isolation from a clean recorded commit.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## Integration checklist

- [x] [28 — Isolated prototype](28-package-boundaries.md#installed-azure-only-prototype-evidence). Verify wheel/sdist payloads,
  clean offline installation and package upgrade/rollback, cross-version report replay and installed dependency/notice inventory.

- [ ] [48 — Distribution profiles](../../pci-01r/issues/48-two-distributions.md) after tickets 46 and 47. Identify a clean source
  SHA and one version for the AWS-only and compatibility builds. Record wheel, sdist and image manifests and checksums, and
  the package and dependency boundaries for the Azure candidate.
- [ ] [49 — AWS independence gate](../../pci-01r/issues/49-aws-gate.md). Use a clean recorded `main` SHA before Azure integration.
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
- [ ] Obtain explicit authorization for opt-in integration after ticket 49 and the artifact gates pass. Verify the legacy default
  and compatibility route, the opt-in Azure entry point and cross-provider preservation. The separate default-switch decision remains
  in [ticket 31](31-controlled-switch.md).
