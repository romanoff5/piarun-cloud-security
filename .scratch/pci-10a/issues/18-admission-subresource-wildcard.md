# PCI-10A.18 — Match the subresource wildcard as the API server does

Status: needs-info
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.10](10-cluster.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-03 (High).

## Problem

`_resource_matches` in [admission_matching.py](../../../piarun/rules/kubernetes/admission_matching.py) treats `pods/*` as subresources
only. In the Kubernetes v1.37.4 API server, `pods/*` also matches a request for `pods` itself, because the wildcard matches an empty
subresource. AD-02 and AD-04 are affected.

| Declaration, for a required Pod `CREATE` validation | Result today | Correct result |
|---|---|---|
| Policy or binding excludes `pods/*` | Secure | Flagged: the policy does not apply to Pods |
| Policy includes `pods/*` | Flagged | Secure |

The first row is the serious one. A policy that does not protect Pods is reported as compliant. The likely cause in practice is an author
who meant to exclude subresources only.

## Scope

Correct the matcher. The complete expected behaviour, taken from
[the v1.37.4 matcher](https://github.com/kubernetes/kubernetes/blob/v1.37.4/staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/predicates/rules/rules.go):

| Pattern | Request `pods` | Request `pods/status` |
|---|---|---|
| `pods` | Match | No match |
| `pods/*` | **Match** (today: no match) | Match |
| `pods/status` | No match | Match |
| `*` | Match | No match |
| `*/*` | Match | Match |
| `*/status` | No match | Match |

The coverage matrix does not change, because the present behaviour is a defect against the approved requirement.

## Out of scope

Selector, parameter and equivalence logic, several bindings for one policy, new permissions, inherited implementation reuse, live
assessments and integration into `main`.

## Acceptance criteria and required tests

- A table test covers all twelve cells above through the public rule, not through the private function.
- AD-02 and AD-04 are flagged when `pods/*` is excluded in the policy, and when it is excluded in the binding.
- AD-02 is secure when `pods/*` is included in the policy, and when it is included in the binding.
- An excluded `pods/status` or `*/status` still leaves a Pod `CREATE` validation secure.
- The existing test `test_resource_wildcards_distinguish_base_and_subresource_requests` still passes unchanged.
- Expected results are written by hand from the source above, not derived from the implementation.
- The new tests fail when the correction is removed. Record that check.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Record changed files, sources,
provenance, test commands and results, residual gaps and the commit SHA. Mark done only with evidence.

## Compatibility and rollback

Rule IDs, evidence fields and permissions do not change. No production report or exception uses these rules yet. Revert the commit to roll back.

## Acceptance evidence — 2026-12-30

Implementation `5115c016e` (full SHA in progress). Shared checks, environment and provenance: [progress](../progress.md#2026-12-30--pci-10a17-19).

| Criterion | Result |
|---|---|
| Twelve cells through the public rule | Passed, through AD-02. |
| AD-02 flagged when `pods/*` is excluded in the policy or in the binding | Passed. |
| **AD-04 flagged in the same cases** | **Not met as written.** AD-04 is incomplete, no longer secure. See the open question. |
| AD-02 secure when `pods/*` is included in the policy or in the binding | Passed. AD-04 is secure too. |
| Excluded `pods/status` or `*/status` leaves a Pod `CREATE` secure | Passed for AD-02 and AD-04, in the policy and in the binding. |
| `test_resource_wildcards_distinguish_base_and_subresource_requests` | Passes unchanged. |
| Expected results by hand from the source | Yes. The v1.37.4 matcher was read and agrees with all twelve cells. |
| New tests fail without the correction | Yes. Six of 15 fail, before the correction and again when it is removed. |

### Open question

AD-04 judges failure handling of the deny bindings that cover a request. If none covers it, AD-04 is unknown by design. An exclusion of plain
`pods` gave this result before this ticket. The [coverage matrix](../coverage-v1.md#admission-and-namespace-policy) says the same: an unresolved
binding is unknown, and the control is separate from binding scope. A flagged AD-04 would need a change of that requirement and of
`validating_admission.py`. This ticket excludes both: its scope is the matcher, and it says that the matrix does not change.

Recommendation: correct the criterion to "AD-02 is flagged, AD-04 is incomplete". AD-02 already reports the missing protection. The present
result is fixed by `test_failure_handling_of_an_excluded_pod_is_never_secure`. The ticket is done when the owner accepts this, or decides that
AD-04 shall flag a missing scope.
