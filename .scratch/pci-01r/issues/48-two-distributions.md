# 48 — Single Independent Distribution

Status: needs-triage
Phase: PCI-08. Size: L (re-estimate after inventory). Blocked by: [47](47-scan-application.md), [46](46-large-reports.md).
Approval: owner strategy decision 2027-01-01; implementation acceptance with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md).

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
