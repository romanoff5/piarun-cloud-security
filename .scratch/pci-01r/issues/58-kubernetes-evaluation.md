# 58 — Kubernetes: independent KSPM implementation

Status: needs-triage
Phase: PCI-10A. Size: XL (split before implementation). Blocked by: [49](49-aws-gate.md).
Approval: requirements approved by the owner (E-62); implementation starts only on the owner's explicit instruction.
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

## Tests and acceptance

- Independent synthetic coverage for all four outcomes and managed/self-managed API variants; collection gaps, access denial, paging and unsupported versions never appear secure.
- Document and verify applicable modern security requirements, observed evidence, rule disposition, minimum RBAC and supported API/SDK versions.
- Pass existing offline, cross-provider, architecture, provenance, inherited-lines, dependency, packaging, compatibility, report and performance gates before a switch.
- No inherited Kubernetes implementation dependency in the new adapter; no weakening of tests, permissions, license or notices; no changes to unrelated provider scope.
- Owner approves the new implementation and switch; no legacy removal until replacement acceptance and retirement conditions are met.

## Rollback

Keep the existing adapter and historical reports until the approved switch; retain the documented rollback path under the programme rules. This requirements-only update changes no runtime behavior.
