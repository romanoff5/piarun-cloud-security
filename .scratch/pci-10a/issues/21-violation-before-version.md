# PCI-10A.21 — Decide on an observed violation before the server version

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.07](07-workloads.md), [PCI-10A.08](08-identity.md), [PCI-10A.09](09-network.md), [PCI-10A.11](11-storage.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-06 (Medium).
Rechecked on `4502d9ac7`.

## Problem

Six controls check that the server is 1.36 or 1.37 before they look at the declared value. A clear violation is therefore unknown on 1.35, on
1.38 (released on 2026-12-16) and whenever `/version` cannot be read. The [decision contract](../coverage-v1.md#decision-contract) says that an
observed violation remains flagged.

| Control | Declaration in the audit | 1.36, 1.37 | 1.35, 1.38, version unreadable |
|---|---|---|---|
| WI-10 | AppArmor `Unconfined` | Flagged | Unknown |
| WI-14 | `procMount: Unmasked` | Flagged | Unknown |
| WI-16 | A host in a probe | Flagged | Unknown |
| NET-06 | An external IP that is not approved | Flagged | Unknown |
| ID-03 | An unapproved automatic mount | Flagged | Unknown |
| SC-03 | A Secret volume without selected keys | Flagged | Unknown |

The checks are in `confinement.py`, `network_services.py`, `identity_tokens.py` and `workload_secrets.py` in
[piarun/rules/kubernetes](../../../piarun/rules/kubernetes/).

## Scope

Treat two cases differently.

1. **The violating value is written in the object.** This is WI-10, WI-14, WI-16, NET-06, and ID-03 with an explicit
   `automountServiceAccountToken: true`. Flag it for every server version, also if the version is unknown. If ID-03 does not know the name of the
   ServiceAccount, the evidence says so. It stays unknown only if the profile approves this workload for some ServiceAccount.
2. **The violation follows from a default.** This is SC-03 with no selected keys, and ID-03 without any automount setting. A known server
   version is still required. Check in the versioned Kubernetes documentation whether the same default applies in 1.35 and 1.38, and record for
   each default the minor versions for which it was verified. Do not reuse one shared version set for all of them.

Everything else keeps its result. A compliant or absent value on an unverified version stays unknown. A profile that says external IPs are not
served keeps its present NET-06 result.

## Out of scope

Workload profiles for 1.35 or 1.38, the version controls CL-01 to CL-03, and the retry of `/version`
([PCI-10A.27](27-request-retry.md)).

## Acceptance criteria and required tests

- Each explicit violation in case 1 is flagged on 1.35, 1.36, 1.37, 1.38 and with an unreadable version.
- For the same versions, a compliant and an absent value give the results described above.
- An approved AppArmor profile, external IP or token mount is not flagged on any version.
- Each default in case 2 is tested on a verified version, on an unverified version and with an unknown version.
- The evidence contains the observed version, or states that it is unavailable.

## Compatibility and rollback

Some results change from unknown to flagged. Rule IDs and permissions do not change. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

WI-10, WI-14, WI-16 and NET-06 now retain observed violations before version inference. ID-03 retains an explicit true mount when
the default account cannot be inferred and no approval could apply. An exact approval for a known ServiceAccount retains its prior
decision. An unresolved account with a potential approval stays unknown. Scope exclusions and the ID-06 version boundary are preserved.

| Default | Verified minors | Official evidence |
|---|---|---|
| ID-03 ServiceAccount automount | 1.35–1.38 | Pod, then account setting, then enabled by default in the [1.35.12](https://github.com/kubernetes/kubernetes/blob/v1.35.12/plugin/pkg/admission/serviceaccount/admission.go) and [1.38.0](https://github.com/kubernetes/kubernetes/blob/v1.38.0/plugin/pkg/admission/serviceaccount/admission.go) admission code. The policy assesses the declaration. |
| SC-03 selected Secret volume keys | 1.35–1.38 | Empty selection maps all keys in `MakePayload` in [1.35.12](https://github.com/kubernetes/kubernetes/blob/v1.35.12/pkg/volume/secret/secret.go) and [1.38.0](https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/volume/secret/secret.go). The projected Secret source uses the same helper. |

The guarded workload, token, storage, network and condition selection passed 346 cases, including 29 new declaration cases.
The prior default assertions now distinguish the verified versions from unreadable, 1.34 and 1.39. No permissions or shared contracts change.
The [test ledger](../../../docs/pci/ledger/pci10a-kubernetes-version-observations.json) records the source evidence.
The subsequent full guarded run also verifies the updated forward-1.38 compatibility assertions for explicit WI-16 and NET-06 violations.
