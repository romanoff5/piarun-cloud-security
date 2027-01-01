# Azure parallel development authorization

Status: approved for isolated foundation work (PCI-09A-01, 2026-12-30)
[Spec](spec.md) · [Programme charter](../pci-programme/spec.md) · [Existing decisions E-56 and E-64](../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md)

The owner approved the isolation exception and assigned foundation work on `ticket-50`. The amendments below are applied on that
branch. This assignment is offline only, with no push or merge. Ticket 49 still gates integration and any default switch. The
[PCI roadmap](../pci-01r/spec.md) and [decision log](../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#azure-workstream-decision) record the decision.

## Proposed AGENTS.md addition

Insert after the existing PCI-10A exception in Development workflow.

> **Exception for PCI-09A only (owner, [date and decision ID]):** On separate explicit assignment, isolated Azure work in
> `.scratch/pci-09a/spec.md` may be implemented and tested before ticket 49 in a separate clone or worktree on
> `ticket-50`, based on a recorded clean commit of `origin/main`. Restrict it to Azure-owned code, fixtures, tests, rules, docs,
> and isolated packaging/bridge prototypes. Reuse shared Piarun contracts. Coordinate required shared changes as separately
> scoped work after the gate; never modify the AWS or Kubernetes worktrees, and keep AWS-only artifacts free of new Azure code,
> dependencies, plugins, entry points and data. Ticket 49 remains mandatory before integrating the replacement into `main`
> or switching its default adapter. Existing offline, provenance, quality, branch, push, hook and acceptance rules apply.
> This exception alone authorizes neither implementation without assignment nor live testing or default switch.

## Proposed ticket 49 addition

Insert a separate **Parallel Azure work** subsection adjacent to the existing Parallel Kubernetes work subsection.

> The AWS independence gate does not depend on PCI-09A. After explicit owner assignment and approval of the PCI-09A exception,
> isolated Azure implementation and offline testing may proceed on `ticket-50` before this gate. Assess AWS-only artifacts from a
> recorded clean commit of `main` after ticket 48. Exclude the Azure work branch, new Azure implementation, SDK/Graph dependencies,
> plugins, entry points and data. A gate pass remains mandatory for Azure integration into `main` and any default switch. It does
> not approve Azure acceptance, retirement, live testing or licensing autonomy.

## Proposed parent-ticket additions

Keep the existing `Blocked by` lines and IDs. Add the paragraphs below under each parent approval line, clarifying which parts its
formal dependencies bind. Link the child plan from each. Replace the three existing “one release” fallback clauses only after the
owner chooses an explicit compatibility period for the current committed-main delivery model.

| Parent | Proposed text |
| --- | --- |
| [50](../pci-01r/issues/50-azure-foundation.md) | Under the approved PCI-09A exception and separate owner assignment, isolated foundation development and offline testing may run on `ticket-50` before ticket 49. Ticket 49 remains mandatory for integration, parent acceptance and any default switch. Follow the child plan at `../../pci-09a/execution.md`, including the credential compatibility decisions. |
| [51](../pci-01r/issues/51-azure-collectors-1.md) | Isolated collector work may start after the required foundations in `../../pci-09a/execution.md` have passed in `ticket-50`. Ticket 50 remains the parent dependency for integration and acceptance. Keep AWS and Kubernetes paths and artifacts separate. |
| [52](../pci-01r/issues/52-azure-collectors-2.md) | Isolated collector work may start after the required foundations in `../../pci-09a/execution.md` have passed in `ticket-50`. Ticket 50 remains the parent dependency for integration and acceptance. Any new service beyond the approved matrix requires scope review. |
| [53](../pci-01r/issues/53-azure-rules.md) | A separated writer may develop rules for independently specified capabilities after the corresponding collector contract is accepted in `ticket-50`. Both collector parents remain required for parent acceptance. Only verified equivalence keeps an exception association. Changed, historical-only and added rules have explicit dispositions. Independent artifact evidence, ticket 49 and owner switch approval remain necessary for any default change. See `../../pci-09a/execution.md`. |

## Decisions for the owner

| Decision | Proposal | What waits |
| --- | --- | --- |
| Isolation exception and assignment | Approved for isolated foundation on `ticket-50`. Separate working folder and implementation writer roles. | Further implementation beyond the assigned foundation, integration and default switch remain subject to the applicable approval and gates. |
| First supported profile and evidence | Azure Public and Python 3.14, MCSB v1 with current service guidance, scoped reads, legacy reader/profile retained, owner review of changes to exceptions and historical behavior. | Enabled scope for materially changed rules, new provider capabilities, sovereign support and any confirmed preview-only API needed for a supported capability. |
| Authentication compatibility and scope | Explicit CLI, device-code, service principal, file and managed identity paths; keep password auth only in compatibility through the approved window. Confirm tenant/subscription selector design and separate Graph/PIM/management group grants. | Any auth default change, deprecation deadline, extra credential mode, external app registration or additional grant bundle. |
| Packaging, fallback and switching | Keep AWS-only independent, use ticket 48 conventions for Azure profile, switch opt-in first. Agree fallback window and decision records before default switch, retirement or licence change. | Shared integration, production default and legacy retirement. Technical approval does not authorize distribution or licensing changes. |
| External verification | Continue offline by default. If desired later, name disposable account/tenant, operations, regions, cost and cleanup on a separate authorization. | Any live assessment. A branch approval never authorizes one. |

## Collector assignment (2026-12-31)

The owner accepted the [isolated foundation review](foundation-review.md) and assigned implementation of PCI-09A.08–19 on
`ticket-50`. The branch started this work at `1761c37a` with its original recorded base. Independent writers use Microsoft
documentation, documented SDK/API contracts and approved requirements. Validation uses synthetic fixtures and mocked
transports. This assignment permits no live cloud call, GitHub Actions, deployment, push, merge, default switch or changes
to another provider or shared production contracts. Preview APIs, broader credential grants and changes to global SDK pins
need separate owner approval. Ticket 49 still gates formal parent acceptance and any production integration.

The owner authorized one sequential clean-room repair session for ARM identity projection, continuation filters and
the Azure collector ratchet. The repair was independently authored and reviewed with guarded offline checks. The
[collector review](collector-review.md) records the verified scope and remaining capability gaps.

The owner accepted the isolated collector review and assigned rule tickets 20–25 in order on `ticket-50`. Independent
rules are authored sequentially against the [requirements-only handoff](rule-writer-requirements.md). The assignment
ends before any integration, Actions, push, merge or default switch. Ticket 49 still gates integration.

The owner accepted the isolated rule review and assigned [ticket 26](issues/26-engine-evidence.md) on `ticket-50`: the Azure-owned
inventory and evidence bridge with offline validation and local commits. The assignment ends before ticket 27. It permits no
Actions, push, merge or production integration. Ticket 49 still gates integration.

The owner then resolved the local GCP import and started [ticket 27](issues/27-cli-report-compatibility.md) on `ticket-50` (2026-12-31): the
opt-in Azure command, report, replay and historical exceptions. The same limits apply: isolated Azure-owned code, offline validation and local
commits, with no Actions, push, merge, integration or default switch. Ticket 49 still gates integration.

The owner then had the missing `tags` added to the network, compute, storage and Key Vault collectors (2026-12-31), under the same limits.

The owner then had a separate session review this work and its confirmed findings repaired (2026-12-31), under the same limits.

The owner decided about the four rules with different answers (2026-12-31), see the [bridge review](bridge-review.md#equivalence). The changes of two
Key Vault rules were approved, and the owner started a separate writer session for them.

The owner approved the [requirement for public network access of vaults](key-vault-network-rule-requirement.md) (2026-12-31), with its exception to the
writer requirements, and had it sent to the same writer session. The reviewing session checks the result.

The owner had `main` (`08b9f66e2`) merged into `ticket-50` after the reviewed change of the Key Vault network rule (2026-12-31). This brings the current state of
`main` to the isolated branch. It is no integration of Azure into `main`, which ticket 49 still gates, and nothing was pushed.

The owner assigned the completion of the Azure work (2027-01-01): finish the approved functions, among them a usable configuration of the policy-dependent
rules, the permissions and the guide; reconcile with `origin/main`; and integrate once all mandatory prerequisites and acceptance gates pass. The owner
authorised the push of the validated branch, the CI, the merge and the switch under that condition, and the cleanup after it. Ticket 49 may not be bypassed.
It is open, so nothing was merged or switched.
Asked separately, the owner had the branch pushed for the full CI before ticket 49 ("Push now", 2027-01-01).

## Source integration versus activation update (2027-01-02)

Historical entries above accurately record what was authorised at each date and are preserved unchanged. On 2027-01-02 the owner approved
commit `10fe17c068f86aa734cd6cb42aa3940967eb1c23` (`AGENTS.md`, `MODERNIZATION_PROGRESS.md`, `.scratch/pci-01r/issues/49-aws-gate.md`
and `50-azure-foundation.md`), superseding earlier blanket prohibitions on merging independent inactive Azure source into `main` before
ticket 49. This decision does not waive any technical, security, provenance, dependency, licence or AWS-only artifact-exclusion gate.
Ticket 49 remains mandatory for AWS-only artifact acceptance, supported-distribution inclusion, production activation and any default
switch. Synchronisation on 2027-01-02 merges `origin/main` (`6fa6506cf357ffa204bfb4a7b94f0f4eccd877df`) into `ticket-50`
(original local HEAD `b5cdd90666edeedcd3330685e462b319066ced29`, containing remote `eaf8d0bf4fb7f04b4eb6bca009dfc9d867362891`) in merge commit `9a123beeee9ea155b08e91ebe6adfb1feb135025` without
activating Azure or merging into `main`.
