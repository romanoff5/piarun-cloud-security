# PCI-10A.19 — Recognise constrained impersonation grants

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.08](08-identity.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-04 (High).

## Problem

ID-05 checks role definitions for the power to impersonate. `delegated` in
[rbac_permissions.py](../../../piarun/rules/kubernetes/rbac_permissions.py) knows only the verb `impersonate`. Kubernetes also has
constrained impersonation, behind the feature gate `ConstrainedImpersonation`, which is Beta and on by default since 1.36. Its verbs and most
of its resources are not recognised, so a role that grants them is **secure** on both supported versions, 1.36 and 1.37.

The same gap affects `verbs: ["*"]` on `users`, `groups`, `serviceaccounts` or `nodes` in `authentication.k8s.io`. That grant includes the new
verbs and is also secure today.

## Kubernetes behaviour

From the v1.37.4 [impersonation filter](https://github.com/kubernetes/kubernetes/tree/v1.37.4/staging/src/k8s.io/apiserver/pkg/endpoints/filters/impersonation)
and [RBAC verb matching](https://github.com/kubernetes/kubernetes/blob/v1.37.4/pkg/apis/rbac/v1/evaluation_helpers.go). All resources are in
`authentication.k8s.io`.

| Verb | Resources |
|---|---|
| `impersonate:user-info` | `users`, `groups`, `uids`, `userextras/<key>` |
| `impersonate:serviceaccount` | `serviceaccounts` |
| `impersonate:arbitrary-node` | `nodes` |
| `impersonate:associated-node` | `nodes`, limited by the server to the node of the requesting ServiceAccount |

- A constrained request also needs an action grant, `impersonate-on:<mode>:<verb>`, on the target resource. An action grant alone gives no power.
- The older `impersonate` verb still works and needs no action grant.
- RBAC matches a verb exactly or by `*`. A verb such as `impersonate:*` matches nothing.

## Scope

- Flag a rule that has a verb from the table, or `*`, on a resource that belongs to that verb, unless the exact rule is approved.
- Do not flag an `impersonate-on:` grant alone. Like the other ID-05 decisions, the result describes a definition and does not depend on whether
  the action grant exists in another role.
- Do not make the result depend on the server version. The declaration is explicit evidence.
- Keep all present results for `bind`, `escalate` and `impersonate`.
- Add the verbs, resources and sources to the ID-05 row of the [coverage matrix](../coverage-v1.md#identity-and-rbac). The requirement itself
  does not change. Share one coverage revision with [PCI-10A.17](17-pod-os-scope.md) if both land together.

## Out of scope

Correlation of identity and action grants, effective access of a subject, new permissions, impersonation requests, inherited implementation
reuse, live assessments and integration into `main`.

## Acceptance criteria and required tests

- Every verb and resource pair in the table is flagged in a Role or ClusterRole, and secure with an exact approval.
- `verbs: ["*"]` is flagged on each resource in the table.
- A verb on a resource of another mode is not flagged, for example `impersonate:serviceaccount` on `nodes`.
- `impersonate-on:user-info:list` on `pods` alone, `impersonate:*`, and an invented verb such as `impersonate:other` are not flagged.
- The same verbs in an unrelated API group are not flagged. `apiGroups: ["*"]` is flagged.
- A rule limited by `resourceNames` is flagged with those names in the evidence.
- An unreadable rule beside a constrained grant leaves the grant flagged and the coverage incomplete.
- A mutation that removes one verb or one resource from the table fails a test. This includes `uids`, which no present test protects.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Record changed files, sources,
provenance, test commands and results, residual gaps and the commit SHA. Mark done only with evidence.

## Compatibility and rollback

Results change from secure to flagged for these grants. Rule IDs, severity and permissions do not change. No production report or exception
uses this rule yet. Revert the commit to roll back.

## Acceptance evidence — 2026-12-30

Implementation `ff87b09fc` (full SHA in progress). Shared checks, environment and provenance: [progress](../progress.md#2026-12-30--pci-10a17-19).

| Criterion | Result |
|---|---|
| Every pair of the table in a Role and a ClusterRole, exact approval | Passed for seven pairs. A different approval does not cover the grant. |
| `verbs: ["*"]` on each resource | Passed. |
| Verb on a resource of another mode | Passed. All 17 other combinations are not flagged. |
| Action grant alone, `impersonate:*`, invented verb | Passed. Not flagged. |
| Unrelated and core API group, `apiGroups: ["*"]` | Passed. |
| `resourceNames` in the evidence | Passed. |
| Unreadable rule beside a grant | Passed. Flagged, with incomplete coverage. |
| Mutations | Each verb and each resource was removed from the table in turn, and each resource of the older verb, including `uids`. Every one fails a test. |

Residual gaps: for `impersonate:associated-node` the server asks for the resource name `*`. A rule limited to node names is therefore flagged
although RBAC never matches it, as the criterion on `resourceNames` requires. Whether an action grant exists is not assessed. The rule text
and references of ID-05 are unchanged.
