# PCI-10A.30 — Protect security conditions with tests

Status: ready-for-agent
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.07](07-workloads.md) to [PCI-10A.10](10-cluster.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-15 (Medium).
Rechecked on `4502d9ac7`.

## Problem

The audit changed single conditions in the rules and ran all Kubernetes tests. Eight changes that weaken a control are still not detected:

| Undetected change | Control | File in `piarun/rules/kubernetes` |
|---|---|---|
| `SYS_PTRACE` is accepted as an added capability | WI-08 | `isolation.py` |
| The sysctl `net.ipv4.tcp_mem` is accepted | WI-13 | `confinement.py` |
| The SELinux type `spc_t` is accepted | WI-15 | `confinement.py` |
| A rule limited by `resourceNames` counts as administrative | ID-01 | `rbac_permissions.py` |
| `deletecollection` on Secrets is ignored | ID-04 | `rbac_permissions.py` |
| The port range 1–65535 does not count as unrestricted | NET-04 | `network_peers.py` |
| A kubelet before 1.25 may be three minor versions old | CL-03 | `cluster_versions.py` |
| The quantity suffix `k` means 1 instead of 1,000 | WH-03, WH-04 | `budgets.py` |

A later edit could introduce one of these errors without a failing test. The audit also found that several defects stayed hidden because
fixtures used the most convenient input.

## Scope

Tests only. If a test shows a defect in the product, record it and stop; do not correct it here.

- Test each allowlist completely against a list written by hand from the Kubernetes documentation: capabilities, sysctls for 1.36 and 1.37, and
  SELinux types. Add values that are close to an allowed one but not allowed.
- Test every verb of ID-04 alone, and the effect of `resourceNames` in ID-01.
- Test the boundaries of the port range, of the version skew for kubelets 1.24 and 1.25, and of every quantity suffix.
- Add common real inputs that no fixture has yet, such as a Pod with injected sidecars and defaults filled in by the API server.

## Out of scope

Corrections of rules, a mutation testing dependency and coverage targets. The narrow range 1–65534 is audit finding K8S-19.

## Acceptance criteria and required tests

- Each of the eight changes makes at least one test fail. Record the change and the failing test.
- Expected values are written by hand with their source, not imported from the product code.
- The existing tests and assertions do not change.
- If [PCI-10A.23](23-administrative-in-effect.md) has changed ID-01 before, the test follows the approved definition.

## Compatibility and rollback

No product code changes. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.
