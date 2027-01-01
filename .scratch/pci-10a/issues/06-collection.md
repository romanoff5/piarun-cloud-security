# PCI-10A.06 — Resource collection and normalization

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.04](04-discovery.md), [PCI-10A.05](05-rbac.md).

## Scope

Implement typed inventory, stable identities, pagination, bounded concurrency and explicit gaps.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Synthetic multi-page, throttled, malformed, denied and cancelled responses preserve unrelated evidence.
- no silent truncation.
- deterministic identities and cleanup.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Accepted interface

[`KubernetesProvider`](../../../piarun/providers/kubernetes/provider.py) implements the Piarun provider contract using the selected
authenticated session. Stable references include the cluster account, API group and plural resource, the namespace when applicable,
and the original object name. API version and object UID remain separate observed fields. The server version is a cluster setting at
`serverVersion`. Only selected services are collected. Full namespace scope uses projected P11 enumeration with per-namespace list paths.
An explicit namespace subset is marked partial for the affected services because the shared inventory cannot represent namespace completeness.
An incomplete enumeration retains known namespaces and marks each dependent service partial. Namespace enumeration is reused for admission
when selected. The [approved 24 grants](../permissions-v1.md) and [47 controls](../coverage-v1.md) remain the collection baseline.

Kubernetes list RBAC grants can expose secret-bearing fields and raw customer content in the response. The provider requests only
version and discovery metadata via the SDK. It requires an explicitly supplied [`ProjectedListReader`](../../../piarun/providers/kubernetes/projection.py)
associated with the selected cluster account to obtain any object page. The source must apply the [permissions matrix](../permissions-v1.md)
field allowlist before transfer into the scanner and attest incomplete projection on any omission beyond observed field absence. The provider
checks each exact `GET` collection path and pagination query against the existing RBAC guard. It validates the returned structure against
the [resource](../../../piarun/providers/kubernetes/resource_fields.py) and [workload](../../../piarun/providers/kubernetes/workload_fields.py)
field schemas. Derived fields cover approved default class, volume source type, classified token projection settings and probe or lifecycle
host override markers. An invalid item is discarded with a partial gap. A missing reader emits `ProjectionUnavailable`. There is no native
full-object or metadata-only list fallback, Secret object request, unbounded namespace list, arbitrary API group request or manifest change.

Each list uses an opaque continuation under one `resourceVersion`. A request asks for 250 objects and consumes every returned item.
Throttled and timed-out reads can retry the same page twice, with 250 ms and 500 ms delays. Changed snapshots, repeated continuations,
expired tokens, malformed pages and the 100,000-page safety budget each produce an explicit gap. The provider retains validated records
already received. The provider stream drains active requests on cancellation or early close. The caller retains ownership of session closure.
The upstream semantics were verified 2026-12-29 against the [API concepts guide](https://kubernetes.io/docs/reference/using-api/api-concepts/),
[object naming and IDs](https://kubernetes.io/docs/concepts/overview/working-with-objects/names/) and the
[v1.38 API reference](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.38/) used in the approved matrix. The offline SDK is
`kubernetes==37.0.3` with the server and Python support limits in the [compatibility matrix](../compatibility-v1.md).

## Acceptance evidence

| Criterion | Result |
|---|---|
| Synthetic multi-page, throttled, malformed, denied and cancelled responses preserve unrelated evidence. | Passed. Tests cover continued lists, retries and exhausted throttling, invalid pages/items, projection and RBAC denial, version and sibling resources, and cancellation with observed evidence. |
| No silent truncation. | Passed. A 251-item response is retained. Changed snapshots, repeated tokens, expired tokens and the page budget preserve prior evidence with partial gaps. |
| Deterministic identities and cleanup. | Passed. Inventory sorts same-name objects by scope, preserves dotted names and UIDs, detects duplicate identities and drains requests on cancellation or early close. |
| Approved permissions and provenance. | Passed. Tests cover all 21 resource allowlist entries, exact scope and absent projection. The 24-row matrix is unchanged. Component and test provenance pass the ledger gate. |

Started from `f0bdf5595a08c9dcbf4681b615a35800e6672243`. Implementation commit `99b9ecf0c963d49c87efccf699da3c43ae98ed53`.
[Progress](../progress.md#2026-12-29--pci-10a06) records changed files, 335 passing tests and the scoped architecture checks.
[PCI-10A.07](07-workloads.md) is eligible for offline work. Cluster object availability in production still depends on an independently
reviewed upstream projection and a separate integration gate. Managed-cluster behavior and live authorization remain unverified.

Update of 2027-01-01: the adapter now has its own reader, which filters the lists inside the scanner. See [PCI-10A.32](32-scanner-filter.md).
