# 48 — Single Independent Distribution

Status: needs-triage
Phase: PCI-08. Size: L (re-estimate after inventory). Blocked by: [47](47-scan-application.md), [46](46-large-reports.md).
Approval: owner strategy decision 2027-01-01; implementation acceptance with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md).
Specification: [PCI-08 distribution architecture](../../pci-08/spec.md) · [10-task execution plan](../../pci-08/execution-plan.md).

## Goal

One independent installable Piarun distribution, initially AWS-only. No compatibility distribution. Azure and Kubernetes follow ticket 49 and their own acceptance gates.

## Scope

- Inventory and eliminate inherited runtime imports, provider registration, entry points, assets, SDK dependencies, build inputs and installation paths from the independent artifacts.
- GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are planned unsupported platforms; reject their invocation explicitly. Preserve independently authored requirements and historical report data compatibility.
- Use explicit packaging allowlists; exclude local .reference/ from wheel, sdist, container, tests shipped in artifacts and Git. Verify tracked legacy files are retired after dependency migration; do not rely on ignore rules to untrack them.
- Keep necessary tracked migration/reference code until dependent gates pass; coordinate retirement with PCI-11. No history rewrite or removal of mandatory notices.
- Keep Azure/Kubernetes isolated until ticket 49 passes. Do not include their code or dependencies in the AWS gate artifacts.
- Preserve installation, upgrade and rollback to a prior version; no requirement to build or maintain a compatibility distribution.

## Tests and acceptance

Build wheel, sdist and image; inspect contents and resolved dependencies; install in a clean environment without ScoutSuite; run synthetic AWS scan and historical report reading. Verify unsupported providers are absent from registration/help and cannot trigger inherited runtime. Plant reference files and verify exclusion. Preserve all existing security, performance, provenance and acceptance gates. Verify rollback and installation. Repeat artifact checks after Azure and Kubernetes integration.

## Rollback

Reinstall the prior validated version; retain migration evidence and mandatory notices.


## Single distribution decision (2027-01-01)

This replaces the former two-distribution requirement; the filename remains stable for existing links.

## Upstream ticket handoff and finalisation alignment (2027-01-01)

- Require accepted [46](46-large-reports.md) report integrity/performance evidence and [47](47-scan-application.md) independent runtime/CLI contract evidence before packaging acceptance. Reuse their synthetic fixtures for installed-wheel and container smoke tests, including historical reports and large reports.
- Verify the AWS-only registry, unsupported-provider rejection before authentication, and absence of migration-only bridges, inherited runtime and deferred-provider SDKs in installed artifacts. No compatibility distribution. Keep Azure/Kubernetes integration behind ticket 49 and their own gates.
- Maintain a tracked retirement inventory for PCI-11 with paths, dependencies, owners and acceptance evidence. Repeat artifact checks after retirement and combined-provider integration. For PCI-12 provide provenance, clean-install results, artifact manifests and positive-control reference scans; preserve required notices and archival evidence. No history rewrite, destructive cleanup or licence change without separate owner approval.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.

## Implementation preparation (2027-01-02)

Decomposed into 10 narrow child tasks in [execution-plan.md](../../pci-08/execution-plan.md) with target architecture in [spec.md](../../pci-08/spec.md). Documentation only; implementation has not started. `T48-01` to `T48-05` are immediately executable before tickets 46 and 47; `T48-06` to `T48-10` remain blocked by tickets 46, 47 and owner decisions `OD-48-1` to `OD-48-3` (plus `L-04` for image publishing and Docker daemon availability for `T48-07`).

## T48-02 execution refinement (2027-01-02)

The standalone verifier is decomposed into [five sequential slices](../../pci-08-t48-02/spec.md) for the local model. Resume existing implementation from its verified checkpoint; retain all parent criteria and packaging cutover dependencies. No additional implementation, acceptance or activation is implied by this planning change.
