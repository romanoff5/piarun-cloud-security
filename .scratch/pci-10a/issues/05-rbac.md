# PCI-10A.05 — Read-only RBAC contract

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.02](02-coverage.md), [PCI-10A.04](04-discovery.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements least-privilege collection and explicit coverage gaps.

## Scope

Define minimum namespaced and cluster-scoped read/discovery permissions and operation allowlist.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Manifest and matrix agree.
- negative tests reject writes, wildcard permissions, secret retrieval and forbidden subresources.
- denied access remains unknown.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Accepted interface

The [read-only manifest](../rbac/kspm-read-only.yaml) contains two role definitions and matches all 24 rows in the
[approved permissions matrix](../permissions-v1.md). It defines 13 namespaced and eight cluster-scoped `list` grants, plus ten exact
non-resource `get` paths. The roles have no automatic grants to other roles or subjects. Where authorized, bind
`piarun-kspm-namespaced-read` using a `RoleBinding` in each selected namespace. Bind `piarun-kspm-cluster-read` with a
`ClusterRoleBinding` to the approved scan identity when cluster evidence is enabled. Binding the namespaced role cluster-wide would
grant access across namespaces, beyond the selected scan scope. Use a dedicated approved identity and account for its other additive
grants. [Kubernetes RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/),
[RBAC good practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/).

[`collection_path`](../../../piarun/providers/kubernetes/rbac.py) builds approved stable-v1 collection routes with one explicit namespace
where required. The authenticated transport enforces bodyless `GET`, the approved HTTPS origin and Host, exact discovery/version URLs
and exact list routes. The permitted list query fields are `limit` and `continue`. The transport rejects writes, arbitrary paths,
cross-namespace lists, watches, credential endpoints, subresources and request overrides before sending credentials. Discovery and the
guard share the same stable version path builder. [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/),
[authorization request attributes](https://kubernetes.io/docs/reference/access-authn-authz/authorization/).

An HTTP denial remains unavailable evidence and maps to a collection gap. Discovery advertisements and the manifest alone do not
establish effective permissions. Resource `list` grants also do not constrain fields returned by Kubernetes. Ticket 06 must establish
an approved read-side projection before using the resource routes. Where that boundary cannot be met, the required evidence remains
unavailable. The roles were validated offline and were not applied to a cluster.

## Acceptance evidence

| Criterion | Result |
|---|---|
| Manifest and matrix agree. | Passed. Verified all resource/verb/scope pairs, all exact paths and transport acceptance for the approved operations. |
| Negative tests reject writes, wildcards, Secret retrieval and forbidden subresources. | Passed. The manifest check rejects broadened grants. The authenticated SDK rejects disallowed requests before the mocked connector can run. |
| Denied access remains unknown. | Passed. A permitted discovery request returning HTTP 403 produces a shared denied gap and an incomplete inventory, without reading the response body. |

Started from `fb299270a1ed31dd38a1b6a48bbe89ba4b2ad45e`. Implementation commit `6ffd96d9d57ac96e07c435b062faaf3a266b8b0d`.
[Progress](../progress.md#2026-12-29--pci-10a05) records 314 passing tests, provenance and deferred gates.
[PCI-10A.06](06-collection.md) is the next eligible isolated ticket. Live authorization and collection are unverified.
