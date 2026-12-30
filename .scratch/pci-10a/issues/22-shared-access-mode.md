# PCI-10A.22 — Report a shared access mode without a CSI attestation

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.11](11-storage.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-07 (Medium).
Rechecked on `4502d9ac7`.

## Problem

SC-06 requires single-Pod access for classified claims. `single_pod_access` in
[claim_controls.py](../../../piarun/rules/kubernetes/claim_controls.py) first asks whether the volume has an attested CSI capability. Without
it the result is unknown, and the access modes are not read. In the audit a classified claim with `ReadWriteMany` was unknown on NFS and on
CSI. This is the clearest violation of the control.

## Scope

- Read the access modes of the claim and the volume first.
- Flag any mode set other than exactly `ReadWriteOncePod`, for every backing type and without an attestation.
- Require CSI and the attestation only for a secure result.

| Observed modes | CSI, attested | CSI, not attested | Not CSI |
|---|---|---|---|
| Only `ReadWriteOncePod` | Secure | Unknown | Unknown |
| Any other known mode, in the claim or the volume | Flagged | Flagged | Flagged |
| Missing or unknown modes | Unknown | Unknown | Unknown |

## Out of scope

Claims whose binding cannot be read. They stay unknown. Runtime mount state.

## Acceptance criteria and required tests

- All nine cells of the table are tested.
- `ReadWriteOnce`, `ReadOnlyMany` and `ReadWriteMany` are each tested, and `ReadWriteOncePod` together with another mode.
- A violation in the volume alone is flagged, and so is one in the claim alone.
- If one side violates and the other cannot be read, the result is flagged and the coverage incomplete.
- Pending and unclassified claims stay not applicable.

## Compatibility and rollback

Some results change from unknown to flagged. The evidence keeps the source type. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

SC-06 now keeps declared broad modes with the reciprocal PVC/PV binding evidence regardless of backing type or CSI attestation.
CSI attestation by volume UID remains necessary for a secure result. Unresolved modes remain visible beside a known violation.
The guarded storage, workload storage and compatibility selection passed 56 tests, including 14 new cases. The architecture ratchet
passed. The [coverage row](../coverage-v1.md#sensitive-configuration-and-storage) and storage ledgers carry the decision. No grants changed.
