# PCI-10A.23 — Detect roles that are administrative in effect

Status: ready-for-agent
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.08](08-identity.md), [PCI-10A.19](19-constrained-impersonation.md). The owner approved the decision below on 2026-12-30.
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-08 (Medium).
Rechecked on `4502d9ac7`.

## Problem

ID-01 treats a role as administrative only if one rule has `*` for API groups, resources and verbs. See `administrative` in
[rbac_permissions.py](../../../piarun/rules/kubernetes/rbac_permissions.py) and `administrative_binding` in
[identity_bindings.py](../../../piarun/rules/kubernetes/identity_bindings.py). The audit found three gaps:

| Binding to | ID-01 today |
|---|---|
| A role with every verb written out, for all groups and resources | Secure |
| A role with `verbs: ["*"]` on all resources of the core, apps and RBAC groups | Secure |
| `cluster-admin`, classified as administrative in the profile, but its role object could not be read | Unknown |

ID-02 and ID-05 flag the first two role definitions. They do not show which subject holds the power.

## Owner decision

Approved on 2026-12-30: a role is administrative if its rules together, without `resourceNames`, meet one of these conditions:

1. **All resources:** `get`, `list`, `watch`, `create`, `update`, `patch`, `delete` and `deletecollection`, or `*`, on all resources of all groups.
2. **Can extend its own rights through roles:** `escalate` and `update` or `patch` on `roles` or `clusterroles`. Creating a
   role alone does not extend the rights of its author.
3. **Can extend its own rights through bindings:** `bind` on `roles` or `clusterroles`, and one of `create`, `update` or `patch` on
   `rolebindings` or `clusterrolebindings`.
4. **Classified:** the profile names the role as administrative. This decides by name, also if the role object is missing or incomplete.

Write access to roles or bindings alone is not enough, because the API server
[prevents privilege escalation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#privilege-escalation-prevention-and-bootstrapping)
without `escalate` or `bind`.

Condition 4 changes the [coverage row](../coverage-v1.md#identity-and-rbac), which now makes every unresolved role unknown. Conditions 2 and 3
add findings for roles that manage RBAC. These need an approval in the profile if they are intended.

## Scope

- Evaluate the conditions over all rules of a role, because powers can be split over several rules.
- Show in the evidence which condition applies and which rules meet it.
- For a classified role that cannot be read, flag the unapproved subject and keep the coverage incomplete.
- Revise the ID-01 coverage row.

## Out of scope

Powers that a subject collects through several bindings, impersonation (ID-05), workload creation and other indirect escalation paths.

## Acceptance criteria and required tests

- The three gaps in the table are flagged for an unapproved subject and secure with an exact approval.
- Each condition is tested in one rule and split over two rules.
- Conditions 1 to 3 fail if one required power is missing: each single verb of condition 1, `escalate` or `bind`, or the write access.
- `escalate` with only `create` on roles does not count.
- A rule limited by `resourceNames` does not count.
- A RoleBinding to an administrative ClusterRole keeps its namespace scope in the evidence.
- A role that is not classified and cannot be read stays unknown.

## Compatibility and rollback

More bindings are flagged. Rule ID and permissions do not change. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.
