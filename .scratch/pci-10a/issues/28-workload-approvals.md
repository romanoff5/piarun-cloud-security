# PCI-10A.28 — Approve intended workload privileges exactly

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.07](07-workloads.md). The owner approved the decision below on 2026-12-30.
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-13 (Medium).
Rechecked on `4502d9ac7`.

## Problem

The [coverage matrix](../coverage-v1.md#workload-isolation) allows approvals for WI-01, WI-03, WI-04, WI-05 and WI-11. `WorkloadProfile` in
[workload_profile.py](../../../piarun/rules/kubernetes/workload_profile.py) has no input for them. Network, storage and monitoring agents that
need such a setting are always flagged. The only way out is an exception.

## Owner decision

An approval names a workload. The Pods of a controller have generated names, and the projection does not show which controller owns a Pod. An
approved DaemonSet would be secure while each of its Pods stays flagged.

Approved on 2026-12-30: project the controlling owner reference of a Pod (kind, name and UID). It needs no new grant, because Pods are already listed. A
Pod then uses the approval of its controller only if all of these are true:

- The referenced DaemonSet, StatefulSet or Job was collected, and its UID agrees.
- The controller has the approval.
- The controller template declares the same setting for the same container or volume.

Limits accepted with this decision:

- Whoever can create Pods can also write an owner reference. The third condition limits this to privileges that the controller already has, but
  the reference is not proof of origin. The evidence must say so.
- Pods of a Deployment belong to a ReplicaSet, which is not collected. They stay flagged.

## Scope

- Add approvals that name the control, the workload kind, namespace and name, and the container or volume. For WI-01 they also name the flag:
  `hostNetwork`, `hostPID` or `hostIPC`.
- An approval covers nothing but its named setting. Missing approvals mean that nothing is approved.
- Show in the evidence that an approval was used, and whether it came through a controller.
- Project the owner reference, and add it to the [permissions matrix](../permissions-v1.md).
  First confirm in the v1.37 API reference or source that these three controllers own their Pods directly, and which reference fields they set.

## Out of scope

Excluded namespaces or wildcards, which would hide new workloads. Approvals for the other workload controls. Host path values, which are not
collected.

## Acceptance criteria and required tests

- For each of the five controls: approved, not approved, and approved for another namespace, kind, name, container or volume.
- An approved `hostNetwork` does not approve `hostPID`.
- A new privileged container in an approved workload is flagged.
- With the owner reference: a matching Pod is secure. A Pod with a wrong UID, an uncollected controller, a non-controlling reference or a
  setting that the template lacks is flagged.
- An incomplete list of controllers never makes a Pod secure.

## Compatibility and rollback

A profile without approvals gives the present results. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

The guarded workload, collection, compatibility and engine selection passed 263 tests, including 18 new cases. Architecture passed.
Exact approvals bind the control and workload kind, namespace, name and each applicable flag or member. A Pod-level HostProcess
declaration requires approvals for all affected containers. Inherited writable-root approval requires the template to declare the same
value. An incomplete list cannot establish controller approval.

The Kubernetes 1.37.4 [DaemonSet](https://github.com/kubernetes/kubernetes/blob/v1.37.4/pkg/controller/daemon/daemon_controller.go),
[StatefulSet](https://github.com/kubernetes/kubernetes/blob/v1.37.4/pkg/controller/statefulset/stateful_set_utils.go) and
[Job](https://github.com/kubernetes/kubernetes/blob/v1.37.4/pkg/controller/job/job_controller.go) controllers own Pods directly. The
[controller reference helper](https://github.com/kubernetes/kubernetes/blob/v1.37.4/staging/src/k8s.io/apimachinery/pkg/apis/meta/v1/controller_ref.go)
sets kind, API version, name, UID and the controller flag. The projection retains those fields only. Reports explicitly retain the
declared-reference nature of the evidence. The [permission matrix](../permissions-v1.md) uses the already approved lists.
