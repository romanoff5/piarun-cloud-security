# PCI-09A — Independent Azure provider

Status: isolated Azure development complete, with rule profiles and generated permissions. The source and behavior review is accepted. Under the 2027-01-02 owner decision, inactive source integration is separated from production activation: source-integration gates remain open before merging into `main`, and ticket 49 blocks AWS-only artifact acceptance, supported-distribution inclusion and production activation.
Base: `origin/main` at `e8628361d18d695f79fffd79279198f7bb246c51` (2026-12-30).
Assignment: [Azure parallel planning](../pci-01r/azure-parallel-planning.md). Roadmap item: M07 / PCI-09A.
Charter: [PCI programme charter](../pci-programme/spec.md) and [PCI ticket conditions](../pci-01r/spec.md#conditions-for-every-ticket).

## Outcome

An independent Azure adapter collects security posture evidence from Microsoft Entra ID and Azure Resource Manager. It feeds the existing
Piarun inventory, Assessment Engine and report contracts. The first target is Azure Public Cloud on Python 3.14, with explicit tenant and
subscription selection. A compatibility route keeps historical reports, CLI and exceptions usable while the replacement is opt-in. E-56
ended the provider freeze and kept ticket 50's dependency on the [AWS independence gate](../pci-01r/issues/49-aws-gate.md) (superseded for inactive source integration by the 2027-01-02 owner decision; ticket 49 remains mandatory for AWS-only acceptance, supported-distribution inclusion and production activation).

Parent tickets remain [50 — foundation](../pci-01r/issues/50-azure-foundation.md),
[51 — collectors 1](../pci-01r/issues/51-azure-collectors-1.md), [52 — collectors 2](../pci-01r/issues/52-azure-collectors-2.md) and
[53 — rules and acceptance](../pci-01r/issues/53-azure-rules.md). [Execution plan](execution.md) maps their child tickets and gates.
[Authorization PCI-09A-01](authorization.md) approves isolated foundation work on `ticket-50` and retains ticket 49 for integration
and default switch (superseded for inactive source integration by the 2027-01-02 owner decision; ticket 49 remains mandatory for activation and supported-distribution inclusion). The other decisions in that record remain open.
[Foundation start](foundation-start.md) records the first guarded checks, compatibility evidence and SDK blockers.
[Foundation review](foundation-review.md) records isolated implementation, verification and the boundary before service collectors.
The [coverage matrix](coverage.md#isolated-catalogue-at-the-2027-01-01-checkpoint) and [historical dispositions](legacy-rules.md#current-dispositions)
record the current rule set and open decisions. The [report review](report-review.md) records the accepted report slice and targeted follow-up.
The [integration checklist](issues/30-integrate-opt-in.md#integration-checklist) records the remaining artifact and authorization gates.

## Boundaries and reuse

- Implement Azure API calls and SDK mapping under `piarun/providers/azure/`. Import direction follows [ADR 1](../../docs/adr/0001-separate-package-with-a-bridge.md).
  Compatibility wiring belongs in `ScoutSuite/bridge/`. Reuse `piarun.providers.contract.Selection/Provider`, `RunContext`, typed
  `Inventory`, `Resource`, `Setting`, `Place`, `Gap`, `AssessmentEngine` and the schema 1 mapping. No Azure SDK in the model, engine,
  rules, or report. Reuse shared result, exception, asset and report paths when their contracts suffice.
- Reports continue to use [schema 1 and external identifiers](../../docs/pci/EXTERNAL-CONTRACTS.md) under
  [ADR 2](../../docs/adr/0002-internal-model-and-external-formats.md). The subscription is the account for collection. A requested
  multi-subscription scan uses one tenant-scoped Entra inventory with explicit references and separately attributable subscription places.
  Keep the legacy tenant report identity and external service paths through the compatibility mapping where proven. Tenant-only evidence
  must not be attributed to an arbitrary subscription. Record ADR/contract decisions if current model cardinality or identity is insufficient.
- New control mappings use stable MCSB v1 and applicable Azure service baselines with current service guidance for superseded features.
  Track v2 preview separately. Follow [coverage and scope](coverage.md), the [legacy rule crosswalk](legacy-rules.md), and
  [permissions and API strategy](permissions.md). Rules describe read-only posture and actionable remediation. Azure Policy
  assessments and Defender recommendations can be sourced evidence with origin, freshness and scope, and do not alone prove compliance.
- No production credentials, ambient credential discovery, resource writes, secret-value reads, service probes, workload content or live
  assessments. Unverified sovereign endpoints and additional services are capabilities with explicit unsupported or unassessed status.
  AWS and Kubernetes use their own workstreams, branches, artifacts, and decisions. No shared production changes in isolated Azure work.

## Evidence and completeness

Record source operation/API version, cloud, tenant, account, service, Region, scope, resource ID, and observation time as applicable.
Keep full original resource IDs and names, timestamps, policy modes, reason codes, relationships and diagnostic contact emails when
needed. Each collector owns an allowlist of models and fields, including treatment of user-controlled tags. Never retrieve a sensitive
operation to inspect its response. Exclude credentials, keys, app settings and connection strings, protected settings, raw logs or content,
and blanket serialization of SDK models. Document intentional field exclusions and test that they survive report conversion safely.
Use safe service/error codes and vetted request IDs in diagnostics, without token material, cursors, raw SDK bodies or request headers.

Keep a stable normalized key (cloud + tenant + subscription or tenant scope + canonical resource or object ID) and preserve original
identifiers. Treat ARM identifiers case-insensitively where the resource contract permits and keep the original spelling. Child items
use stable content keys. Test ordering, case variants, scope collisions, moves and cross-account references. Translate legacy shortened
IDs only through verified aliases with collision detection. Follow operation pagination to completion, preserving earlier pages and
recording a scoped gap after a failed continuation. Use bounded task fan-out, per-origin retry budgets, cancellation and closed clients.
Valid empty lists, documented optional absence, unsupported capabilities, 401/403, terminal 429/5xx, partial pages and malformed evidence
each have explicit semantics. [ADR 3](../../docs/adr/0003-outcomes-are-derived-and-unknown-is-one.md) keeps flagged items visible and
derives finding status from outcomes and gaps. Missing or denied evidence never becomes secure.

## Acceptance and rollback

- Provenance evidence and classified dispositions for every targeted artifact, including notices and the independently authored work
  identified in the [inventory](provenance.md). Independent requirements, writing and checking are separately recorded.
- Every scoped operation has a documented stable API/version, read permission, field map, published availability, mock and explicit gap
  behavior. Every inherited rule, condition, profile and historical identifier has a verified disposition. Newly proposed controls have
  evidence identifiers plus positive, negative, absent/unsupported and collection-error cases. Uncovered candidates remain visible.
- Guarded synthetic Python 3.14 tests cover Graph and ARM credentials/transports, pagination, cancellation, determinism, denial and
  volume; include cross-provider smoke/contract gates and unaffected-provider imports. JSON/SQLite, escaped offline HTML, CLI and
  exception round trips run through normal entry points. [Compatibility and acceptance](compatibility.md) defines the artifact and switch gates.
- Review opt-in behavior before a default change. Roll back via explicit compatibility adapter/profile and the existing side-by-side
  installation selector. Preserve report files and exception history, and require separate authorization before retiring the legacy path.
  No technical acceptance or distribution change alters licence obligations.
