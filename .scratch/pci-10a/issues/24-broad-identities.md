# PCI-10A.24 — Assess bindings to anonymous and other broad identities

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.08](08-identity.md). The owner approved the decision below on 2026-12-30.
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-09 (Medium).
Rechecked on `4502d9ac7`.

## Problem

ID-07 looks only at subjects of kind `Group`. Kubernetes represents an unauthenticated request as the **user** `system:anonymous` in the group
`system:unauthenticated`. In the audit a ClusterRoleBinding from `system:anonymous` to a role that reads Secrets was secure in ID-07 and in
ID-01, also with that name in the profile. If the role is approved under ID-04, nothing shows that anybody can use it.

There are also no default broad identities. `broad_groups` in
[identity_profile.py](../../../piarun/rules/kubernetes/identity_profile.py) is empty until somebody fills it, and the control is then unknown.

## Owner decision

Approved on 2026-12-30: these are the defaults. A profile can extend or replace them.

| Kind | Name | Meaning |
|---|---|---|
| User | `system:anonymous` | Requests without authentication |
| Group | `system:unauthenticated` | Requests without authentication |
| Group | `system:authenticated` | Every authenticated identity |
| Group | `system:serviceaccounts` | Every ServiceAccount of the cluster |

Kubernetes creates three [discovery bindings](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#discovery-roles) for such groups:
`system:basic-user`, `system:discovery` and `system:public-info-viewer`. Also approved: they are not accepted silently. They are a named,
optional approval set, because an approval names a binding and not the present content of its role.

The [coverage row](../coverage-v1.md#identity-and-rbac) speaks of groups only. It needs a revision.

## Scope

- Match broad identities by kind and exact name.
- Ship the defaults and the optional approval set.
- Keep the possibility to state that the policy is unavailable, which stays unknown.
- Change the rule text from groups to identities. Keep the rule ID.

## Out of scope

Groups of one namespace (`system:serviceaccounts:<namespace>`), except by exact name in a profile. Groups from external identity providers.

## Acceptance criteria and required tests

- Each default identity is flagged without an approval and secure with an exact approval, in a RoleBinding and in a ClusterRoleBinding.
- A group named `system:anonymous` and a user named `system:authenticated` do not match the defaults.
- With the default profile, the three discovery bindings are flagged. With the optional set they are secure.
- The optional set does not approve another role or an additional subject in the same binding.
- An unreadable subject beside a broad identity leaves the identity flagged and the coverage incomplete.

## Compatibility and rollback

The default result changes from unknown to a decision. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

ID-07 now matches the approved four default principals by kind and name. `broad_identities` can replace the set or mark it unavailable.
Configured `broad_groups` extend it. `DISCOVERY_BINDING_GRANTS` is an opt-in approval set for exact default binding, role, scope and
principal combinations. The control checks the bindings' declarations and does not establish access to a running cluster.
The guarded identity, compatibility and condition selection passed 261 tests, including 15 new cases. Architecture passed. The
[coverage row](../coverage-v1.md#identity-and-rbac) and identity ledgers record this policy change. No grants or rule IDs changed.
