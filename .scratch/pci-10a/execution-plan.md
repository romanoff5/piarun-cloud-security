# PCI-10A execution plan

Parent: [Ticket 58](../pci-01r/issues/58-kubernetes-evaluation.md). Approved requirements: E-62/E-64. Documentation only; implementation requires the owner's separate start instruction.

| Ticket | Scope | Dependencies |
|---|---|---|
| [PCI-10A.01](issues/01-architecture.md) | Architecture and integration boundaries | None |
| [PCI-10A.02](issues/02-coverage.md) | Coverage and compatibility matrices | PCI-10A.01 |
| [PCI-10A.03](issues/03-auth.md) | SDK and authentication | PCI-10A.02 |
| [PCI-10A.04](issues/04-discovery.md) | API discovery and capabilities | PCI-10A.03 |
| [PCI-10A.05](issues/05-rbac.md) | Read-only RBAC contract | PCI-10A.02, PCI-10A.04 |
| [PCI-10A.06](issues/06-collection.md) | Resource collection and normalization | PCI-10A.04, PCI-10A.05 |
| [PCI-10A.07](issues/07-workloads.md) | Workload and image hygiene | PCI-10A.06 |
| [PCI-10A.08](issues/08-identity.md) | Identity and access security | PCI-10A.06 |
| [PCI-10A.09](issues/09-network.md) | Network exposure and isolation | PCI-10A.06 |
| [PCI-10A.10](issues/10-cluster.md) | Cluster and admission configuration | PCI-10A.06 |
| [PCI-10A.11](issues/11-storage.md) | Storage and sensitive configuration | PCI-10A.06 |
| [PCI-10A.12](issues/12-managed.md) | Managed and self-managed compatibility | PCI-10A.07, PCI-10A.08, PCI-10A.09, PCI-10A.10, PCI-10A.11 |
| [PCI-10A.13](issues/13-engine.md) | Assessment Engine and evidence integration | PCI-10A.12 |
| [PCI-10A.14](issues/14-reporting.md) | Reporting, CLI and packaging | PCI-10A.13 |
| [PCI-10A.15](issues/15-review.md) | Independent provenance and architecture review | PCI-10A.14; ticket 49 |
| [PCI-10A.16](issues/16-switch.md) | Final acceptance and controlled switch | PCI-10A.15; ticket 49 |
| [PCI-10A.17](issues/17-pod-os-scope.md) | Audit repair: workloads without a declared OS | PCI-10A.07 |
| [PCI-10A.18](issues/18-admission-subresource-wildcard.md) | Audit repair: admission subresource wildcard | PCI-10A.10 |
| [PCI-10A.19](issues/19-constrained-impersonation.md) | Audit repair: constrained impersonation | PCI-10A.08 |
| [PCI-10A.20](issues/20-label-coverage.md) | Audit repair: label coverage of a projection | PCI-10A.06, PCI-10A.09, PCI-10A.10 |
| [PCI-10A.21](issues/21-violation-before-version.md) | Audit repair: violations before the server version | PCI-10A.07, PCI-10A.08, PCI-10A.09, PCI-10A.11 |
| [PCI-10A.22](issues/22-shared-access-mode.md) | Audit repair: shared access modes without a CSI attestation | PCI-10A.11 |
| [PCI-10A.23](issues/23-administrative-in-effect.md) | Audit repair: roles that are administrative in effect | PCI-10A.08, PCI-10A.19 |
| [PCI-10A.24](issues/24-broad-identities.md) | Audit repair: anonymous and other broad identities | PCI-10A.08 |
| [PCI-10A.25](issues/25-exception-identity.md) | Audit repair: exception identity | PCI-10A.13 |
| [PCI-10A.26](issues/26-unregistered-load-balancers.md) | Audit repair: unregistered load balancers | PCI-10A.09 |
| [PCI-10A.27](issues/27-request-retry.md) | Audit repair: retry of transient failures | PCI-10A.03, PCI-10A.04, PCI-10A.06 |
| [PCI-10A.28](issues/28-workload-approvals.md) | Audit repair: exact workload approvals | PCI-10A.07 |
| [PCI-10A.29](issues/29-compact-evidence.md) | Audit repair: compact report evidence | PCI-10A.13, PCI-10A.25 |
| [PCI-10A.30](issues/30-condition-tests.md) | Audit repair: tests of security conditions | PCI-10A.07 to PCI-10A.10 |
| [PCI-10A.31](issues/31-valid-declarations.md) | Audit repair: valid declarations and the version of a policy | PCI-10A.07, PCI-10A.09, PCI-10A.11 |
| [PCI-10A.32](issues/32-scanner-filter.md) | Filter object lists inside the scanner | PCI-10A.05, PCI-10A.06, PCI-10A.27 |

## Agent workflow

Use separate worktree/clone and ticket-58 branch; record current origin/main SHA. Select the lowest numbered eligible unfinished ticket, verify dependencies and actual contracts, and complete one slice at a time. Use fresh independent implementation sessions without inherited Kubernetes source, rule text, templates or fixtures. A separate reviewer supplies external compatibility inventory. Keep branch-local provenance and progress; commit small reversible changes and record acceptance evidence before continuing. Follow existing push authorization and hooks. No integration into main before ticket 49; ticket 14 may prepare isolated tests before that gate but cannot complete production integration. Coordinate shared files; do not touch the AWS worktree. No live cloud/cluster tests. Do not weaken architecture, provenance, licensing, regression or offline gates. No default switch without separate owner approval. If blocked, record the reason and choose an independent eligible slice; never mark an unverified gate passed.
