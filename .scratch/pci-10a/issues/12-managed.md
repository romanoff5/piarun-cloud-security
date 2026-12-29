# PCI-10A.12 — Managed and self-managed compatibility

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.07](07-workloads.md), [PCI-10A.08](08-identity.md), [PCI-10A.09](09-network.md), [PCI-10A.10](10-cluster.md), [PCI-10A.11](11-storage.md).

## Scope

Validate supported EKS, AKS, GKE and self-managed API variants using synthetic fixtures.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Version/distro matrix exercised.
- managed responsibility and unsupported APIs explicit.
- no cloud control-plane duplication or live cluster access.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Acceptance evidence · 2026-12-29

| Criterion | Result |
|---|---|
| Version and distribution matrix exercised | Passed. Eighteen 1.36.8/1.37.4 scenario rows cover self-managed, EKS, AKS and GKE modes. Separate cases cover Windows, stable forward discovery, outside-target versions, versioned field semantics and pinned SDK decoding. |
| Managed responsibility and unsupported APIs explicit | Passed. The matrix records provider responsibility, beta-only admission, missing and denied list evidence, partial Nodes and unverified CNI and CSI capabilities. Vendor kubeconfig exec shapes fail before SDK construction. |
| No duplication of cloud control-plane checks or live access | Passed. The change consists of synthetic tests and evidence. Guarded execution rejected inherited and AWS provider imports and kept external network and credential access disabled. |

Implementation `dd603dbc92119e9e3079f00655e458497f75ddd0` updates the [compatibility matrix](../compatibility-v1.md#offline-validation-from-pci-10a12),
adds the [platform](../../../tests/test_pci_10a_compatibility.py) and [version/SDK](../../../tests/test_pci_10a_compatibility_features.py)
fixtures, extends [auth configuration tests](../../../tests/test_pci_10a_auth_config.py), and records
[provenance](../../../docs/pci/ledger/pci10a-kubernetes-compatibility-tests.json). [Branch progress](../progress.md#2026-12-29--pci-10a12)
records commands, results and residual gaps. Reverting the slice removes its tests and evidence. Runtime behavior, dependency pins,
the 24 approved grants and existing registrations stay as established in PCI-10A.11.

[PCI-10A.13](13-engine.md) can start on separate assignment. Runtime identity, live API and feature verification, a production
projection, registration and reporting remain open. No push, main integration or GitHub Actions run occurred.
