# PCI-10A.07 — Workload and image hygiene

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independent rules, evidence and acceptance tests.

## Scope

Evaluate Pod Security Standards and observable workload/controller and image-reference configuration.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Independent four-outcome tests for each rule.
- distinguish pod and controller evidence.
- no image scanning or raw workload contents.
- coverage matrix updated.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Accepted interface

[`workload_rules(profile)`](../../../piarun/rules/kubernetes/workloads.py) returns 20 independently authored rules with the approved
`KSPM-WI-01`–`KSPM-WI-16` and `KSPM-WH-01`–`KSPM-WH-04` IDs. The rules evaluate only [projected W evidence](../permissions-v1.md) and
the observed P21 server version where required. `AssessmentEngine` receives the isolated rule selection explicitly. Live Pods, Deployments,
StatefulSets, DaemonSets, Jobs and CronJobs are separate subjects. Evidence preserves the cluster and resource reference, namespace, UID,
API version, container identity where applicable, setting location, profile version and decision fields. No permissions, reporting schema,
exception mapping, CLI registration or default adapter changes are required.

The caller selects a declaration policy pinned to Kubernetes 1.36 or 1.37. The profile defaults prohibit host namespace sharing, direct
hostPath declarations, privileged and HostProcess declarations, host ports and probe host overrides. Linux checks require explicit known OS
(superseded by [PCI-10A.17](17-pod-os-scope.md): an undeclared OS is assessed), use observed Pod/container precedence, and use the pinned sysctl list. Host port approvals use protocol/port pairs. Seccomp and AppArmor
allow RuntimeDefault or an explicitly approved local profile. Structured AppArmor, proc mount defaults and probe host checks use the
observed supported server version. The SELinux check covers type and user/role override declarations. These decisions do not certify
admission or kernel enforcement. The versioned standards and precedence were checked on 2026-12-29. [PSS 1.36](https://v1-36.docs.kubernetes.io/docs/concepts/security/pod-security-standards/),
[PSS 1.37](https://v1-37.docs.kubernetes.io/docs/concepts/security/pod-security-standards/),
[security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/),
[sysctls](https://kubernetes.io/docs/tasks/administer-cluster/sysctl-cluster/).

The image rules check the projected digest syntax and exact registry/port plus repository path boundaries. An implicit registry requires an
explicit default from the profile. The digest policy accepts SHA-256 references. There is no registry access, image pull, attestation or
vulnerability scanning. Unapproved origins can admit untrusted artifacts and mutable tags can select different artifacts. The rules identify
those declarations so maintainers can pin approved images. [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/).

CPU and memory requests cover app containers and long-lived sidecars. Memory limits also cover regular init containers. Both checks exclude
ephemeral containers, require positive quantities under the baseline policy, and require at least one millicore for CPU. Pod-level declarations
may supply a missing container field only under an explicit profile confirming that capability on an observed supported version. Evidence
identifies where the quantity was declared. Finite init containers are identified by their projected restart policy and the native sidecar
marker is `Always`. Incomplete projected workload pages yield unknown for affected subjects. Unrelated complete pages retain their outcomes.
[Pod-level resources](https://kubernetes.io/docs/tasks/configure-pod-container/assign-pod-level-resources/),
[sidecar containers](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/).

## Acceptance evidence

| Criterion | Result |
|---|---|
| Independently specified four outcomes for each rule. | Passed. Tests cover each rule's secure, insecure, unknown and not-applicable behavior, severity, resource identity and empty denied inventory. |
| Distinct Pod and controller evidence. | Passed. Synthetic provider and engine inputs preserve stable subject identities, exact Pod/template paths, container identity and sibling evidence. |
| Approved projected evidence. | Passed. App, init and ephemeral scope is explicit. Partial projected pages stay unknown. Raw probe destinations are rejected and no registry or workload runtime is contacted. |
| Coverage matrix updated. | Passed. The implementation and rule IDs are linked from the matrix and all 47 requirements and 24 read-only rows are preserved. |

Started from `33cb8b80fc97b41df02fb50de68c9f1e4e916ed9`. Implementation `9c5b72c7cc28f1eed9d0c581eb12b528e763d4fa`.
[Progress](../progress.md#2026-12-29--pci-10a07) records changed files, 418 passing offline tests and architecture/provenance checks.
[PCI-10A.08](08-identity.md) is eligible for separate offline work. Production still requires the approved upstream projection and
integration, managed-platform validation and historical report/exception checks. Deployed behavior was not verified in this slice.
