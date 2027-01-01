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

## Agent workflow

Use separate worktree/clone and ticket-58 branch; record current origin/main SHA. Select the lowest numbered eligible unfinished ticket, verify dependencies and actual contracts, and complete one slice at a time. Use fresh independent implementation sessions without inherited Kubernetes source, rule text, templates or fixtures. A separate reviewer supplies external compatibility inventory. Keep branch-local provenance and progress; commit small reversible changes and record acceptance evidence before continuing. Follow existing push authorization and hooks. No integration into main before ticket 49; ticket 14 may prepare isolated tests before that gate but cannot complete production integration. Coordinate shared files; do not touch the AWS worktree. No live cloud/cluster tests. Do not weaken architecture, provenance, licensing, regression or offline gates. No default switch without separate owner approval. If blocked, record the reason and choose an independent eligible slice; never mark an unverified gate passed.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
