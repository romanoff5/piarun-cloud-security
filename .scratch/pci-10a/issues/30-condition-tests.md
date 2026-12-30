# PCI-10A.30 — Protect security conditions with tests

Status: done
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

## Acceptance evidence

The guarded PCI-10A selection passed 912 tests at handover. The new
[condition suite](../../../tests/test_pci_10a_security_conditions.py) passed 84 cases under Python 3.14.4 and pytest 9.2.0.
Each single change was applied to the imported evaluator in a separate guarded process. The cases that failed are listed below.

| Evaluator change | Newly failing case |
|---|---|
| Allow `SYS_PTRACE` | `test_restricted_capabilities` for `SYS_PTRACE` |
| Allow `net.ipv4.tcp_mem` | `test_versioned_sysctl_allowlist` on 1.36 and 1.37 |
| Allow `spc_t` | `test_selinux_type_allowlist` for `spc_t` |
| Ignore the resource-name restriction | `test_named_resources_do_not_make_a_role_administrative` |
| Omit `deletecollection` | `test_each_secret_verb_raises_a_finding` for `deletecollection` |
| Omit the full port range | `test_effective_port_range_boundary` for 1–65535 |
| Allow three older minors for kubelet 1.24 | `test_upstream_version_skew_boundary` for 1.24 against 1.27 |
| Interpret `k` as unity | `test_quantity_conversion_preserves_each_scale` for `1k` |

[Provenance](../../../docs/pci/ledger/pci10a-kubernetes-condition-tests.json) identifies the external expectations. Product files,
existing tests and permissions are untouched. The test-source commit is recoverable with `git log --follow -- tests/test_pci_10a_security_conditions.py`.
