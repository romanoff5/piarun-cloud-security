# PCI-10A — Independent Kubernetes Security Posture Management (KSPM)

Date: 2026-12-29. Status: **implemented on the isolated branch `ticket-58` (PCI-10A.01–13 and 17–32 done; 14–16 blocked)**; see the [follow-up review](followup-review.md#what-still-blocks-the-integration) (E-62, E-64). Under the 2027-01-02 owner decision, inactive source integration is separated from production activation: source-integration gates (including the unresolved GPL-2.0-only / Apache-2.0 SDK licence check, shared `constraints/combined-py314.txt` review, full CI and AWS-only exclusion proof) remain open, and ticket 49 blocks AWS-only acceptance, supported-distribution inclusion and production activation.
Charter: [PCI programme charter](../pci-programme/spec.md). Roadmap: [PCI-10A](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-10a-independent-kubernetes-security-posture-management---effort-xl).
Tracker: [ticket 58](../pci-01r/issues/58-kubernetes-evaluation.md). Before implementation, decompose this phase into independently reviewable tickets with dependencies and acceptance evidence.

## Objective and boundaries

Build a new, independently specified Kubernetes adapter and security rules from scratch, not a translation or line-by-line replacement of the inherited ScoutSuite Kubernetes implementation.
Kubernetes is a container orchestration platform, not a cloud provider; KSPM is a distinct security assessment capability of Piarun Cloud Security. In the scanner architecture a Kubernetes adapter is
still registered through the provider contract, and one cluster is the account of one scan. The same capability must cover self-managed/on-premises clusters and managed clusters (EKS, AKS, GKE);
cloud-provider API checks of the managed control plane remain in their corresponding cloud adapters. Do not infer cloud configuration from the Kubernetes API or double-count evidence.

The old 174-rule inventory and the audited inherited line count are historical scope indicators, not implementation targets. Modern, evidenced security coverage replaces mandatory feature-for-feature
or rule-for-rule parity with ScoutSuite. Do not reproduce obsolete checks merely to match old counts. Preserve compatible external contracts and existing independently authored Piarun code,
tests, and useful rules (E-47); do not rewrite them without a justified separate change. Keep the existing Kubernetes adapter working until the replacement passes its gate and is switched over under
owner approval. No provider or supported capability is silently removed.

This approval changes future requirements only. E-64 permits isolated PCI-10A development in parallel with the AWS workstream, on the owner's separate explicit instruction to start. Earlier wording required the
[AWS Independence Gate](../pci-01r/issues/49-aws-gate.md) before any integration into `main`; under the 2027-01-02 owner decision below, inactive source integration is separated from activation while ticket 49 remains mandatory for AWS-only acceptance, supported-distribution inclusion, production activation and the default switch; PCI-09A/B and PCI-10B–D retain their existing scope and order
decisions. No running scanner, dependencies, permissions, CLI, result schema, license, or deployment is changed by this specification.

## Parallel implementation and integration boundary (E-64)

- The existing [provider contract](../../piarun/providers/contract.py), [inventory model](../../piarun/model/inventory.py) and [engine contract](../../piarun/engine/contract.py)
  provide the starting boundaries, not proof of completed integration. At implementation start, record the latest `origin/main` base commit, verify the actual contracts and import boundaries,
  and identify shared integration needs. Do not depend on the AWS adapter or wait for its collectors, rules, reporting or packaging to be rewritten.
- Use an independent session and a separate clone or worktree on `ticket-58` or the approved split-ticket branches. Do not share the AWS agent's working tree. Follow branch/publish policy
  and coordinate before touching shared files. Keep the new collection, normalization, rules, fixtures and tests provider-specific and use existing Piarun abstractions; do not introduce a
  duplicate engine, runtime or reporting stack.
- Defer shared registry, CLI, model, engine, runtime, report pipeline, packaging, dependency manifest/lockfile and canonical ledger changes to coordinated integration. If a contract change
  is indispensable, record the proposed change, rationale, affected files and tests, coordinate with the AWS workstream and owner, and keep it isolated until resolved. Maintain branch-specific
  provenance, dependency and acceptance evidence for subsequent reconciliation. No conflicting edits, weakened gates, or inherited Kubernetes implementation access to solve integration.
- Slices 1–3 and isolated integration/contract testing from slice 4 may proceed before ticket 49. Under the 2027-01-02 owner decision below, inactive source may integrate into `main` once source-integration gates (including licence compatibility and AWS-only artifact exclusion) pass. No inclusion in AWS-only artefacts, shared production
  registration, production activation, default switch or retirement before ticket 49 passes. The AWS gate remains independently testable and is not blocked by PCI-10A.
- After the AWS gate, reconcile the branch with current `main` without rewriting published history; integrate in reviewable commits, resolve contract drift, reconcile provenance, review
  dependencies and rerun the full existing acceptance and cross-provider gates. The owner must separately approve the Kubernetes switch; preserve the legacy adapter and rollback until
  its retirement criteria are met.

## Requirements and independent sources

Use the maintained [official Kubernetes Python client](https://github.com/kubernetes-client/python), the [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/),
[Security Checklist](https://kubernetes.io/docs/concepts/security/security-checklist/), [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/),
and [RBAC good practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) as starting points. At implementation time, verify supported server versions, the client compatibility
matrix, API lifecycle/deprecations, current security guidance and SDK advisories against official sources. Record the date, exact source versions and links, dependency pin, licensing review and
supported version matrix. Use current applicable CIS Kubernetes Benchmark controls where permitted by their terms; record benchmark/version and control mapping independently rather than copying
benchmark prose. Distinguish managed-cluster responsibility and controls that require evidence outside the API; never present a mapping as proof of compliance.

| Charter requirement | Application here |
|---|---|
| Independent requirements, no inherited expression | Independently author the collection contract, rules, rule text, remediation, fixtures and tests from the sources above and product requirements; isolated implementer session without inherited Kubernetes source, rule text, templates or fixtures |
| Retain own work and compatibility | Reuse the Piarun model, provider contract, Assessment Engine, evidence policies and report pipeline; preserve CLI, result and exception contracts |
| Correctness and regressions | Explicit security coverage matrix, four outcomes, independent synthetic cases, compatibility and cross-provider gates |
| Incremental, reversible | Separate requirements, adapter, rules, reports and switch into reviewable slices; retain old implementation until acceptance |
| Provenance and license | Record sources, design decisions, author/tool, source exposure, reviewer, commit and tests in the ledger; retain applicable GPL and notices, third-party obligations and historical licenses |

## Architecture and collection

- Implement under `piarun` in accordance with [ADR 1](../../docs/adr/0001-separate-package-with-a-bridge.md), [ADR 2](../../docs/adr/0002-internal-model-and-external-formats.md) and
  [ADR 3](../../docs/adr/0003-outcomes-are-derived-and-unknown-is-one.md). SDK calls stay in the adapter; reuse typed inventory, collection gaps, Assessment Engine, rules, evidence and reporting.
  New code must not import ScoutSuite. Do not add a competing engine, report format or independent application just for KSPM.
- Use Kubernetes API Discovery (available API groups, versions, resources and scopes) and supported stable APIs. Negotiate capability per cluster, avoid removed APIs, document supported
  version/distro matrix and test resources that are unavailable, optional, deprecated or denied. An unavailable API is not automatically a security pass; distinguish not applicable and unknown.
- Select an explicit cluster/context and approved authentication mechanism. Support explicit kubeconfig/context and documented appropriate token/certificate mechanisms; cloud authentication
  integrations are separately reviewed where necessary. Never accidentally select a different or ambient cluster. Validate TLS and hostname; no insecure mode or credential leakage. Treat kubeconfig
  executable credential plugins as an explicit trust boundary; do not execute arbitrary commands implicitly. Do not publish config, credentials or customer data.
- Publish a least-privilege read-only RBAC manifest and an operation-to-permission matrix for namespaced and cluster-scoped resources. Use only necessary read/discovery operations and
  narrowly scoped `get`/`list` permissions. No wildcard access, privilege escalation, impersonation, token creation, writes, admission dry-run, exec, attach, port forwarding or log retrieval.
  Never retrieve secret values, service-account tokens, private keys or raw workload contents. Assess references and permitted security metadata; do not get/list Secret objects by default.
  Any future metadata-only access must be separately reviewed and tested to reject fallback to full objects; unavailable secret evidence is unknown.
- Collect paginated inventories with stable cluster/namespace/kind/object identifiers, version-aware normalization, bounded concurrency, timeouts, retry/backoff, cancellation and explicit
  partial collection gaps. Handle denied resources, unavailable API groups, missing fields, malformed responses, pagination failures and throttling without dropping unrelated resources.
  Keep actionable, non-secret evidence; do not silently truncate or count incomplete data as secure.

## Initial security coverage

Before writing rules, document a versioned requirements-to-rule-to-evidence matrix with collection operations, permissions, applicability, source/version, expected outcomes, and rationale
for coverage gaps. Prioritise observed risky configuration rather than reproducing inherited rules. At least the following domains must be covered or explicitly marked unsupported with reason
and owner-reviewed scope; optional extensions are not a blanket claim of complete Kubernetes security.

| Domain | Expected coverage (where evidence is available) |
|---|---|
| Identity and RBAC | Roles, ClusterRoles, bindings, service accounts, overly broad permissions, privileged access relationships, token automount configuration |
| Workload isolation | Pod security standards (privileged containers, host namespaces and mounts, added capabilities, privilege escalation, non-root settings, seccomp); representative workload controllers and Pods |
| Network exposure and isolation | Services, Ingress, NetworkPolicies, namespace and workload isolation; distinguish configuration from actual enforcement and provider-managed networking |
| Admission and namespace policy | Pod Security Admission labels and observable policy/admission resources; limitations for unavailable managed control-plane settings or optional extensions |
| Workload and image hygiene | Image reference policy, unsafe runtime configuration, resource requests/limits where security-relevant; no registry credential reads or image vulnerability scanning |
| Sensitive configuration and storage | Secret references, service-account configuration, persistent volume and storage settings where observable; no secret values or raw application content |
| Cluster posture | Observable cluster/node/version security metadata, relevant configuration and API availability; do not claim inaccessible API server, etcd, node filesystem or cloud control-plane checks |

No active exploitation, runtime agent, image scanning, remediation, admission mutation, node shell access, cloud resource enumeration or arbitrary custom-resource scanning is part of this phase.
Any new capability that requires a different permission or data boundary needs a separate reviewed scope.

## Compatibility, verification and retirement

- Inventory existing independently authored Kubernetes functionality and the external compatibility surface without exposing inherited implementation to the independent implementer.
  Preserve stable CLI flags/exit codes, schema 1, historical reports, rule IDs and exception meanings for equivalent rules. If a legacy rule is not equivalent to the modern requirement, record
  the mapping (retained, changed, replaced, redundant, obsolete, unsupported or retired), reason, expected judgement change, and impact on saved exceptions, comparisons, exports and old reports.
  A non-equivalent rule must not silently reuse an ID or exception meaning; intentional incompatible changes need a separately documented, owner-approved migration and rollback.
- Test each rule against independently specified insecure, secure, unknown and not applicable cases; assert evidence, resource identity, finding status and counts. Use synthetic API responses
  and mocked authentication/transport for managed and self-managed cluster scenarios across the supported version matrix. Include discovery, optional API groups, RBAC denial, expired
  credentials, TLS failure, pagination, rate limits, partial responses, malformed inputs, cancellation, malicious report values and forbidden operation/secret retrieval negative tests.
  Prove new/retained coverage with the versioned coverage matrix and independent expectations, not exact parity with obsolete rule results.
- Run the architecture ratchet, import boundaries, provenance ledger, inherited-lines ratchet, dependency/license/advisory review, regression and offline security checks required by
  [AGENTS.md](../../AGENTS.md). Preserve unrelated AWS, Azure, GCP and other registered provider behavior and tests. Verify offline JSON/SQLite report round trips, complete evidence,
  old-report reading, exception/comparison behavior, secure escaping, packaging and installed-artifact checks, and representative performance/completeness budgets.
- No live cluster test without separate explicit approval naming a disposable non-production cluster, scope, permitted operations, cost and cleanup. Full CI is an implementation gate,
  not a requirement to execute on this documentation-only planning change.
- Before switching, record the coverage matrix, legacy rule disposition, compatibility evidence and limitations, permission matrix, version matrix, provenance and test results. Keep legacy
  implementation available until the new adapter passes and the owner approves the switch; retain rollback as required by the roadmap. Remove only replaced inherited components after
  independent acceptance, replacement test-strength evidence, and the applicable retirement decision. Preserve license, notices and historical obligations; no claim of licensing autonomy here.

## Planned implementation slices

1. Requirements, selected SDK, capability/version matrix, read-only permission matrix, compatibility inventory and independently specified coverage targets.
2. Authentication, API Discovery, adapter runtime and typed collection, with synthetic response contracts.
3. Independent rule groups and evidence coverage, using the existing Assessment Engine; complete the rule disposition and exception mapping.
4. Isolated report/contract testing and integration preparation may proceed on the branch; under the 2027-01-02 owner decision below, inactive source integration into `main` may proceed once source-integration, provenance, licence, full-CI and AWS-only exclusion gates pass. Production activation, shared registration and supported-distribution inclusion wait for ticket 49 and owner-reviewed acceptance.
5. Controlled default switch after acceptance and explicit owner approval, and legacy retirement evidence, with rollback and preserved old reports.

The phase specification and its future tickets must keep these gates; split the implementation into smaller tickets before starting, not one large rewrite.


## PCI-10A split-ticket execution plan (2026-12-29)

The owner-approved planning decomposition is recorded in the [16-ticket execution plan](execution-plan.md). Ticket 58 is the parent; the split fulfils the pre-implementation decomposition requirement. Implementation has not started (historical 2026-12-29 note). E-64 isolation, ticket 49 activation/supported-distribution gate and separate owner switch approval remain unchanged; inactive source integration is separated by the 2027-01-02 owner decision below.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
