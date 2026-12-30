# PCI-10A.25 — Bind every exception to the object and its violation

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.13](13-engine.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-10 (Medium).
Rechecked on `4502d9ac7`.

## Problem

The [reporting candidate](../../../tests/pci_10a_member_candidate.py) gives an exception key only to named members, such as containers. All
other items are accepted by path alone. Several rules put many violations into one such item, for example all subjects of a binding.

| Change after the exception was approved for a binding | Exception today |
|---|---|
| Another broad subject is added | Still applies |
| The binding is deleted and created again | Still applies |

A narrow approval can therefore hide a new and worse problem. The [architecture](../architecture.md#pci-10a14-reporting-integration-proposal)
says that a recreated object does not inherit an exception. That is true only for keyed members.

The existing member key has the opposite weakness. It includes all evidence values, also the policy revision and the server version. An upgrade
of the cluster or the profile would end every exception.

## Scope

Change the candidate only:

- Give every `KSPM-` item a key, including items without a named member. An item without a valid key cannot be accepted.
- Build the key from the rule ID, the cluster, the resource path, the observed UID, the setting, the member and the observed violation.
- Leave out context that does not describe the violation: the policy revision, the server version and server minor. List these fields
  explicitly. A new evidence field counts as part of the violation until somebody adds it to the list.
- Make the key independent of the order of subjects, rules and containers.
- For an item without a resource, such as a missing admission policy, use the cluster and the name of the missing object instead of a UID.
- Correct the architecture text, and document that a changed violation needs a new review.

## Out of scope

The shared exception engine, schema 1, historical exceptions and the production format. These belong to
[PCI-10A.14](14-reporting.md) after [ticket 49](../../pci-01r/issues/49-aws-gate.md). With the present shared engine a path without a key still
accepts an item; record this as a condition for the integration.

## Acceptance criteria and required tests

- An exception ends if a subject, a rule or another violating value is added, and if the object is recreated with another UID.
- It continues if a list is reordered, if the profile revision changes, and if the server version changes.
- This is tested for one control of each domain: identity, workload at Pod level, workload at container level, network, storage, admission and
  cluster.
- An entry with a path and no key accepts nothing.
- An exception of one rule, cluster or namespace does not apply to another.
- Unknown and secure items cannot be accepted.

## Compatibility and rollback

No production exception uses these keys. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

The candidate uses `k2:` keys for object-level and named items and retains the raw member name in the report. An exact keyed entry applies
only to an insecure item. A changed UID, scope, rule or violation requires another review. Non-resource items use the exact named target or
assessed setting. The candidate ignores `profile`, `policyRevision`, `serverVersion` and `serverMinor` when these only describe context.
CL-01 retains the API server version when it is itself the observed violation. Other evidence fields contribute by default. The enumerated
unordered collections are canonicalized independently of order. Ordered evidence retains its sequence.

The guarded exception, reporting and engine selection passed 52 cases, including ten new cases across seven assessment domains. The
shared path-only behavior and historical exception files remain part of the existing compatibility surface. Production compatibility
requires an explicit keyed exception path after Ticket 49.
