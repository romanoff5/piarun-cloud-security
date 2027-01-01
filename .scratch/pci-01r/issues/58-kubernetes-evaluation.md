# 58 — Kubernetes: independent KSPM implementation

Status: ready-for-agent
Phase: PCI-10A. Size: XL (split before implementation). Blocked by: none for isolated planning and implementation; integration into `main` and the default switch remain blocked by [49](49-aws-gate.md).
Approval: requirements approved (E-62); the owner permits a parallel, isolated workstream (E-64). Implementation starts only on the owner's separate explicit instruction; this documentation update does not start it.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).
Specification: [PCI-10A](../../pci-10a/spec.md).

## Goal

Replace the inherited Kubernetes adapter with a new independent Kubernetes Security Posture Management capability, for managed and self-managed clusters, using modern security requirements.
Kubernetes is not a cloud provider; cloud configuration checks remain with the corresponding cloud adapters.

## Scope

- Implement from independent requirements and current official Kubernetes documentation and Python SDK, not by transforming ScoutSuite implementation, rule text or fixtures.
- Use API Discovery and an explicit compatibility matrix; enforce least-privilege read-only RBAC, TLS, explicit cluster selection, and no secret values or mutating operations.
- Reuse the Piarun model, Assessment Engine, existing report pipeline, and independently authored code. Introduce a versioned security coverage and permission matrix.
- Treat historical rule and line counts as legacy inventory, not mandatory feature parity. Preserve existing external contracts, historical reports and exception semantics; require separate owner
  approval and a documented migration for incompatible changes. Document every legacy rule disposition.
- Follow the specification's planned slices, independent provenance, offline tests, regression gates, and retirement conditions; split into implementation tickets before starting.

## Parallel work boundary (E-64)

- Decompose into reviewable tickets first. Start from the latest `origin/main` when assigned; record the base commit and verify the existing provider, inventory, engine and rule contracts before implementation. Use a separate clone or worktree and `ticket-58` (or its approved split-ticket branches), never the AWS agent's working tree.
- Implement using the existing Piarun contracts in provider-specific modules, rules and tests; no dependency on AWS adapters or reuse of inherited Kubernetes expression. Keep changes to shared runtime, model, engine, reporting, registration, CLI, packaging, lockfiles and central provenance/acceptance records out of the parallel lane unless coordinated and indispensable. Record integration proposals and provenance evidence on the isolated branch; do not land competing shared changes.
- Isolated synthetic tests and integration prototypes may run on the branch. Do not merge the replacement into `main`, change defaults, include it in AWS-only artefacts, or retire the legacy adapter before the AWS gate passes. After the gate, reconcile the branch with current `main`, shared contracts and provenance records; run all acceptance gates and obtain owner approval before switching.

## Tests and acceptance

- Independent synthetic coverage for all four outcomes and managed/self-managed API variants; collection gaps, access denial, paging and unsupported versions never appear secure.
- Document and verify applicable modern security requirements, observed evidence, rule disposition, minimum RBAC and supported API/SDK versions.
- Pass existing offline, cross-provider, architecture, provenance, inherited-lines, dependency, packaging, compatibility, report and performance gates before a switch.
- No inherited Kubernetes implementation dependency in the new adapter; no weakening of tests, permissions, license or notices; no changes to unrelated provider scope.
- Owner approves the new implementation and switch; no legacy removal until replacement acceptance and retirement conditions are met.

## Rollback

Keep the existing adapter and historical reports until the approved switch; retain the documented rollback path under the programme rules. This requirements-only update changes no runtime behavior.


## PCI-10A split-ticket execution plan (2026-12-29)

The owner-approved planning decomposition is recorded in the [16-ticket execution plan](../../pci-10a/execution-plan.md). Ticket 58 is the parent; the split fulfils the pre-implementation decomposition requirement. Implementation has not started. E-64 isolation, ticket 49 integration gate and separate owner switch approval remain unchanged.


## Single distribution decision (2027-01-01)

Integrate into the single independent distribution only after ticket 49 and provider-specific acceptance. No legacy runtime availability requirement for deferred providers. Preserve accepted work, historical data compatibility and rollback to prior validated versions.
