# PCI-10A.04 — API discovery and capabilities

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.03](03-auth.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independently specified discovery and explicit coverage gaps.

## Scope

Discover API groups, versions, resources and scopes using supported APIs.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Synthetic version variants, absent optional APIs and denied discovery produce explicit capability states.
- removed APIs are not called.
- no false secure result.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Accepted interface

[`discover`](../../../piarun/providers/kubernetes/discovery.py) accepts the authenticated session and an optional selection of approved
API resources. It requests aggregated discovery v2 at `/api` and `/apis` as needed, uses current metadata, and falls back to the exact
approved group/version when discovery is legacy, stale or structurally insufficient. It uses the stable v1 APIs for the 21 approved
resource kinds. It never follows server-supplied paths or beta APIs. Discovery uses only P23 and P24 from the
[permissions matrix](../permissions-v1.md). [API discovery](https://kubernetes.io/docs/concepts/overview/kubernetes-api/),
[v2 wire shape](https://github.com/kubernetes/kubernetes/blob/v1.37.4/staging/src/k8s.io/api/apidiscovery/v2/types.go),
[legacy discovery example](https://kubernetes.io/docs/tasks/run-application/access-api-from-pod/).

The returned [capabilities](../../../piarun/providers/kubernetes/capabilities.py) name the approved resource, stable version, scope,
recognized advertised verbs and fixed evidence state. `available` means the API advertises that resource and `list` at the expected
scope. Actual authorization requires evidence from a later request. Confirmed absence may be inapplicable when the caller's policy
explicitly permits it. Required absence, unsupported versions or verbs, denial and failure yield shared Piarun `Gap` records. A failed
root or group request leaves other discovery evidence intact. Untrusted redirects are rejected by the authenticated session.

Each response is read within the session's time and connection limits and closed on completion, failure or cancellation. The 16 MiB
per-response limit bounds buffering and parsing of untrusted catalogs, including catalogs with large numbers of extension resources.
Exceeding it or returning HTTP partial content produces an explicit failed capability, with no truncation reported as complete.

## Acceptance evidence

| Criterion | Result |
|---|---|
| Synthetic version variants, absent optional APIs and denied discovery produce explicit states. | Passed. Covered aggregated v2, version-less legacy envelopes, stale fallback, absence and denial, with synthetic and pinned-SDK tests. |
| Removed APIs are never called. | Passed. Tests verified exact discovery paths, stable-only fallback, no obsolete or unapproved requests, and parity with all 21 resource scopes and seven P24 paths. |
| Incomplete evidence cannot appear secure. | Passed. Missing required, denied, malformed, unsupported and partial evidence propagates a collection gap. Confirmed optional absence follows explicit policy. |

Started from `29db69114caf7a3a97e235fd0df43a38af6e9945`. Implementation commit `0329fbe6197929d5cf2a1c5faea7a8852e841ada`.
[Progress](../progress.md#2026-12-29--pci-10a04) records 242 passing offline tests, provenance and deferred gates.
[PCI-10A.05](05-rbac.md) is the next eligible isolated ticket. Live discovery interoperability and collection authorization remain unverified.
