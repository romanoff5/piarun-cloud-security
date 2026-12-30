# PCI-10A.20 — Let a projection state which labels it covers

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.06](06-collection.md), [PCI-10A.09](09-network.md), [PCI-10A.10](10-cluster.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-05 (Medium).
Rechecked on `4502d9ac7`.

## Problem

The [readiness record](../pre-gate-readiness.md) asks a projector to pass only the required label keys and to distinguish omitted evidence from
verified absence. `ProjectedPage` in [projection.py](../../../piarun/providers/kubernetes/projection.py) cannot express this. It has one
`complete` flag, and the rules read a missing label as absent.

Example: a NetworkPolicy selects Pods with `tier NotIn [db]`, and a Pod has the label `tier=db`.

| Projected labels | NET-03 today | Correct result |
|---|---|---|
| `tier=db` is present | Flagged | Flagged |
| The projector left `tier` out and marks the page complete | **Secure** | Unknown |

The same reading is used for NET-05, for protected namespaces selected by label, and for the Namespace labels of AD-01 to AD-04.

## Scope

- Add the covered label keys to the page contract: all keys, or an exact set of keys. This applies to the resources that carry labels, today
  Pods and Namespaces.
- A page of these resources that does not state its coverage covers no key. Do not choose a permissive default.
- Carry the coverage to the rules in the resource evidence. Do not change the shared model.
- A label outside the stated coverage makes the item invalid.
- Evaluate selectors with three results. A selector is false if a covered requirement is false. Otherwise it is unknown if it needs an
  uncovered key.
- Apply this wherever labels are read: `network_policies.py`, `network_selectors.py`, `cluster_evidence.py` and `admission_matching.py`.
- Name the uncovered keys in the evidence of an unknown result.

## Out of scope

The projector itself, the choice of keys by the projector, and labels of other resources.

## Acceptance criteria and required tests

- `matchLabels`, `In`, `NotIn`, `Exists` and `DoesNotExist` on an uncovered key are unknown for Pods and for Namespaces.
- The same five on a covered but absent key keep their present results.
- A selector with one false covered requirement and one uncovered key does not match.
- NET-03, NET-05 and AD-01 to AD-04 each have a test with an uncovered key. None of them is secure.
- An empty selector still matches every Pod without label coverage.
- A second policy that certainly selects the Pod still makes NET-03 secure.
- A page without a coverage statement gives no secure result that depends on a label.

## Compatibility and rollback

The page contract changes. Only test readers implement it today. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

Pods and Namespaces carry coverage through normalized evidence without changes to the common model. All selector operators treat
elided keys as unknown, while a known false conjunct decides non-selection. Empty selectors and definitely selecting network policies
retain their outcomes. Namespace and admission checks include the missing keys in the item evidence. Extra projected label keys invalidate
the item and make collection partial. AD-04 retains the earlier owner decision on missing deny evidence.

The full guarded selection passed 1,108 tests, including 21 new label-coverage cases. Architecture passed for 1,790 files.
The [architecture](../architecture.md#assessment-and-saved-evidence) and [coverage matrix](../coverage-v1.md) record the new contract.
The projector trust boundary and grants are unchanged.
