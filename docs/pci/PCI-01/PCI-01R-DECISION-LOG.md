# PCI-01R Decision log and open questions

Date: 2026-12-25. [Specification](../../../.scratch/pci-01r/spec.md), [charter](../../../.scratch/pci-programme/spec.md).

"Owner" marks a decision given in the owner's instructions. "Proposed" was the state at the review. **On 2026-12-25 the owner approved all of them with the
roadmap**, under the conditions in [Approvals](#approvals-needed).

## Decisions

| ID | Decision | By | Reason | Alternative |
|---|---|---|---|---|
| E-01 | Incremental replacement in a separate `piarun` package in this repository | Owner | Small steps, rollback, one release | New repository, complete rewrite |
| E-02 | Order: AWS first; Azure and Google Cloud are strategic and follow; the other four are evaluated one by one | Owner | Priority of use | Equal order for all |
| E-03 | No provider is removed without explicit approval | Owner | Users may depend on it | Removal to save work |
| E-04 | Confirmed defects are repaired now, in PCI-02A, in inherited files | Owner asked for the phase; content proposed | A false clean result harms users today. These repairs do not count towards independence | Wait for the new engine and adapter |
| E-05 | Minimum provenance governance is the first ticket of PCI-02. Contracts and CI checks stay in PCI-03 | Owner; content proposed | A test without a record of its sources cannot prove anything later | All governance in PCI-03 |
| E-06 | Existing tests stay until a new test is shown to catch the same faults | Owner; method proposed | Coverage in percent does not show whether a test finds errors. Injected faults do | Comparison of coverage in percent |
| E-07 | Results schema 1, rule IDs, exception files, exports, flags and `scout` commands stay external contracts | Proposed | Data file formats and single names are not protected as expression of a program (C-406/10, 39 and 66). A change would break reports, exceptions and scripts without helping independence | Schema 2 and new IDs with aliases, as in revision 1 |
| E-08 | Existing formats are described from observed files | Proposed | C-406/10, 43: using the source to build a similar format element can be partial reproduction | Read the encoder |
| E-09 | The internal model is typed and separate; one module maps it to schema 1 | Proposed | Inside and outside can change at different speeds | One format for both, as today |
| E-10 | PCI-07 is XL and has eight acceptance areas, among them image comparison in CI | Owner; content proposed | The viewer is the largest inherited part of the AWS product, and nothing compares its appearance today | - |
| E-11 | Two distributions from PCI-08: `piarun` with AWS, and a compatibility distribution for the other providers | Proposed | The AWS gate examines delivered files. Without a split it could pass only if providers were removed, which E-03 forbids | Optional dependencies in one wheel: the inherited files would still be in it |
| E-12 | The AWS gate examines artefacts file by file; it says nothing about the repository or its history | Owner; method proposed | An unused inherited file is still distributed | Check of imports at run time |
| E-13 | In PCI-12 and at the AWS gate, similarity scores, line counts and categories only support a decision | Owner | They measure text, not origin or rights | Threshold as pass mark |
| E-14 | Licence questions are split into distribution today (Part A) and later autonomy (Part B) | Owner | Different urgency and different answers | One list |
| E-15 | Open legal questions limit only the actions named in the assessment | Owner; table proposed | They concern claims and distribution, not independent engineering | Stop at PCI-03 until all are answered |
| E-16 | Audit tools compare trees without excluded paths; revision 2 of the figures is official, revision 1 is kept in the reconciliation | Proposed | The earlier search could read excluded files | Filter results afterwards |
| E-17 | Metrics have one source, a file made by a committed tool | Proposed | Several figures of revision 1 could not be repeated | Figures in each document |
| E-18 | Upstream `develop` is not merged | Owner, charter | No further synchronization | Take single changes |
| E-19 | Tickets for all XL phases stand in `.scratch/pci-01r/issues/` with status `needs-triage`. When a phase starts, its specification links them | Proposed | One place for review now; the tracker allows a status only for approved work | A folder for each future phase now |

## Approvals needed

**All were given on 2026-12-25**, with these conditions:

| ID | Approved | Conditions of the owner |
|---|---|---|
| A-01 | Revised roadmap; separate `piarun` package in this repository | Existing regression coverage and mandatory gates stay. Parallel work only where dependencies, baseline and separation of changes are kept |
| A-02 | PCI-02, beginning with minimum governance | Provenance figures stay reproducible; expected behaviour is specified independently |
| A-03 | PCI-02A after the governance ticket | Each repair has a test that shows the original defect and the corrected behaviour |
| A-04 | Exit code 109 when results cannot be written | No conflict with present codes; documented and tested as external contract |
| A-05 | "Incomplete" when assessment data is missing | Missing data never silently becomes a successful assessment |
| A-06 | One narrow repair in a frozen provider (D-09) | No modernisation of that provider |
| A-07, A-08 | Legally required notices in repository, reports and packages | No unnecessary upstream branding; attribution and product identity are kept apart |
| A-09 | Provenance tools read named, Git-tracked source files called `secrets.py` | Source code only; the exception is documented and all other exclusions stay |

Further instructions of the same day:

| ID | Instruction | Where it is kept |
|---|---|---|
| E-20 | The two distributions (E-11) are approved in principle as **profiles of one codebase** with one architecture. There are no two separately maintained products | [Architecture](PCI-01-TARGET-ARCHITECTURE.md#migration), [ticket 48](../../../.scratch/pci-01r/issues/48-two-distributions.md) |
| E-21 | The AWS gate checks the delivered artefacts **and** the boundaries of dependencies | [Ticket 49](../../../.scratch/pci-01r/issues/49-aws-gate.md) |
| E-22 | The `azure-identity` exception ends on 2027-03-31 and is not extended automatically | [Ticket 62](../../../.scratch/pci-01r/issues/62-azure-identity-advisory.md) |
| E-23 | No container image is published while L-02 or L-04 is open | [Licence assessment](PCI-01-LICENCE-ASSESSMENT.md#open-questions) |
| E-24 | PCI-03 starts only after the owner has seen the results of PCI-02 and PCI-02A | [Roadmap](PCI-01-ROADMAP.md#next-step) |
| E-25 | Defects that the tests of PCI-02 find are repaired in PCI-02A if they lose, hide or invent assessment data (A-05). Disagreements about the meaning of a rule are recorded for the owner | [Acceptance](../PCI-02A/ACCEPTANCE.md), [disagreements](../PCI-02/DISAGREEMENTS.md) |
| E-26 | The limits of AGENTS.md get an automated ratchet, proposed as first ticket of PCI-03. Approved with E-28 | [Proposal](../PCI-02/ARCHITECTURE-RATCHET.md) |
| E-27 | Owner, 2026-12-25: X-08, X-10 and X-12 are repaired before PCI-03 | [Disagreements](../PCI-02/DISAGREEMENTS.md), tickets [74](../../../.scratch/pci-01r/issues/74-d18-secrets-with-a-prefix.md) to [76](../../../.scratch/pci-01r/issues/76-d20-public-statements-with-a-condition.md) |
| E-28 | Owner, 2026-12-25: PCI-03 starts, with tickets 71 and 72 first | [Architecture ratchet](../../architecture-ratchet.md) |
| E-29 | Owner, 2026-12-25: X-19 is repaired at once | [Ticket 84](../../../.scratch/pci-01r/issues/84-d21-public-policy-with-a-conditional-deny.md) |
| E-30 | Owner, 2026-12-25: X-22 is repaired too | [Ticket 85](../../../.scratch/pci-01r/issues/85-d22-public-policy-with-a-condition.md) |
| E-31 | Owner, 2026-12-25: X-20 and X-21 are repaired | [Ticket 86](../../../.scratch/pci-01r/issues/86-d23-broad-reads-of-s3.md), [ticket 87](../../../.scratch/pci-01r/issues/87-d24-split-address-ranges.md) |
| E-32 | Owner, 2026-12-25: X-23 is repaired too | [Ticket 88](../../../.scratch/pci-01r/issues/88-d25-split-ranges-in-inherited-rules.md) |
| E-33 | The number of inherited lines is a gate in CI, not only a report. From the target architecture that the owner approved with the roadmap | [Ticket 78](../../../.scratch/pci-01r/issues/78-inherited-lines-go-down.md) |
| E-34 | Owner, 2026-12-25: PCI-03 is provisionally accepted. Final acceptance needs the verification, and the CI on the published commit. The engine waits for this evidence and for the reviewed plan of PCI-04 | [Verification](../PCI-03/VERIFICATION.md), [plan](../../../.scratch/pci-04/spec.md) |
| E-35 | Owner, 2026-12-25: the audited number, the number after changes of the method and the number now are stated apart. The change for the licence text is no replaced code | [Verification](../PCI-03/VERIFICATION.md#inherited-lines) |
| E-36 | Owner, 2026-12-25: experiments with history, shallow or broken repositories only in disposable clones; slow checks on GitHub | `AGENTS.md` |
| E-37 | The gate for inherited lines runs in the Linux job only: same result, a quarter of the time. Accepted by the owner with the verification | [Verification](../PCI-03/VERIFICATION.md#time) |
| E-38 | Owner, 2026-12-26: PCI-03 is finally accepted, and PCI-04 starts as planned | [Plan](../../../.scratch/pci-04/spec.md) |
| E-39 | Owner, 2026-12-26: console, file, helper and exception modules move from PCI-04 to PCI-08. A named adjustment of 390 lines between phases; the total stays | [Ticket 101](../../../.scratch/pci-01r/issues/101-remove-the-old-rule-loading.md) |
| E-40 | Owner, 2026-12-26: a new option `--engine` selects the engine during the transition | [Ticket 94](../../../.scratch/pci-01r/issues/94-bridge-and-package.md) |
| E-41 | Owner, 2026-12-26: the inherited engine is deleted only after the owner has used the new one and confirms | [Ticket 100](../../../.scratch/pci-01r/issues/100-remove-the-old-evaluation.md) |
| E-42 | Owner, 2026-12-26: X-31 and X-32 are repaired in the inherited engine now, not only in the new one | [Ticket 102](../../../.scratch/pci-01r/issues/102-d26-other-forms-of-a-policy.md) |
| E-43 | Owner, 2026-12-26: X-34 is repaired in the frozen provider Google Cloud, and nothing else there | [Ticket 103](../../../.scratch/pci-01r/issues/103-d27-no-projects-is-a-gap.md) |
| E-44 | Owner, 2026-12-26: eleven reasons why the new engine differs are approved: DIFF-03 to DIFF-07, DIFF-09, DIFF-10, DIFF-14 to DIFF-17 | [Differences](../PCI-04/ENGINE-DIFFERENCES.md) |
| E-45 | Owner, 2026-12-26: the rule files and rulesets of DIFF-01, 02, 08, 11 and 13 are repaired for both engines. This allows changes to five firewall rules of Google Cloud and to the ruleset `cis-1.2.0` of Azure, and nothing else in these frozen providers. DIFF-12 was approved on a wrong description; E-46 replaces that | [Ticket 95](../../../.scratch/pci-01r/issues/95-compare-both-engines.md) |
| E-46 | Owner, 2026-12-26: the two names in the Google Cloud ruleset `cis-1.1.0` get the missing `.json` and are not taken out (DIFF-12). Nothing else in this frozen file changes | [Ticket 95](../../../.scratch/pci-01r/issues/95-compare-both-engines.md) |
| E-47 | Owner, 2026-12-26: own code is not written a second time; only what is left of the original is replaced. Ticket 98 is not done, and no module of the [review](../PCI-03/LOCAL-MODULES.md) is written anew. The rule is in `AGENTS.md` | [Ticket 98](../../../.scratch/pci-01r/issues/98-proof-of-a-finding.md), [charter](../../../.scratch/pci-programme/spec.md) |
| E-48 | Owner, 2026-12-26: `run` and `run_async` get the parameter `engine` as the way back for Python programs. This allows four temporary exceptions to the architecture ratchet, which go with ticket 100 | [Ticket 99](../../../.scratch/pci-01r/issues/99-new-engine-is-the-default.md) |
| E-49 | Owner, 2026-12-26: tickets 99, 100 and 101 are done on one branch, followed by one full CI and the merge. This replaces E-41: the inherited engine is deleted before the owner has used the new default. The commit of ticket 99 is the last one with both engines | [Ticket 100](../../../.scratch/pci-01r/issues/100-remove-the-old-evaluation.md) |
| E-50 | Owner, 2026-12-26: the [plan for PCI-05](../../../.scratch/pci-05/spec.md) is approved with its three recommendations. A: AWS gets its own base; the old one stays unchanged for the other providers and is counted for PCI-11. B: X-04, X-07 and X-17 are repaired, not copied. C: an old collector is deleted in the ticket that replaces it | [Ticket 104](../../../.scratch/pci-01r/issues/104-collection-reference.md) |
| E-51 | Owner, 2026-12-26: X-40 to X-43 are repaired before ticket 22 starts | [Ticket 105](../../../.scratch/pci-01r/issues/105-collection-repairs.md) |
| E-52 | Owner, 2026-12-26: a separate agent that has not read the inherited base writes the code of ticket 22 in this repository | [Ticket 22](../../../.scratch/pci-01r/issues/22-provider-runtime.md) |
| E-53 | Owner, 2026-12-26: half of an AWS key stops the scan with an error, and does not select the default credentials (X-44) | [Ticket 23](../../../.scratch/pci-01r/issues/23-aws-authentication.md) |
| E-54 | Owner, 2026-12-26: X-45 is repaired for IAM in ticket 25. Users, roles and policies stay in the report if AWS refuses their tags or content | [Ticket 25](../../../.scratch/pci-01r/issues/25-aws-collectors-iam-kms.md) |
| E-55 | Owner, 2026-12-26: the count of inherited lines ignores plain import lines and the signature of `fetch_all`. Applied to `piarun` only, where 0 is allowed, so that no number of the old packages gets smaller by it | [Ticket 24](../../../.scratch/pci-01r/issues/24-move-local-aws-modules.md) |
| E-56 | Owner, 2026-12-26: Azure and Google Cloud are no longer frozen. SDKs, collectors and security rules may be updated, and those of other providers where needed. `azure-identity` is updated now | [Ticket 62](../../../.scratch/pci-01r/issues/62-azure-identity-advisory.md), tickets 50 to 57 |
| E-57 | Owner, 2026-12-26: the eight faults that ticket 26 found or met are repaired as recommended: X-45 for `ec2:DescribeVpcs`, X-50 to X-52 and X-54 to X-57 | [Ticket 26](../../../.scratch/pci-01r/issues/26-aws-collectors-network.md) |
| E-58 | Owner, 2026-12-28: go on with X-45 and ticket 27. Applied to every service that X-45 names, also to those that tickets 28 and 29 replace later, and to X-60 and X-61, which are of the same kind | [Ticket 27](../../../.scratch/pci-01r/issues/27-aws-collectors-storage-databases.md) |
| E-59 | Owner, 2026-12-28: X-62 to X-64 are repaired as recommended. X-65 stays open, because another ID would break saved exceptions | [Ticket 28](../../../.scratch/pci-01r/issues/28-aws-collectors-logging.md) |
| E-60 | Owner, 2026-12-28: X-58 is repaired. If two RDS snapshots of a VPC have the same name, the cluster snapshot keeps its ID and the instance snapshot, which was missing, gets another one. No saved exception changes its meaning | [Ticket 27](../../../.scratch/pci-01r/issues/27-aws-collectors-storage-databases.md) |
| E-61 | Owner, 2026-12-28: X-66 and X-67 are repaired. If AWS refuses the trails of a Region or the description of a stack, what depends on them is unknown | [Ticket 28](../../../.scratch/pci-01r/issues/28-aws-collectors-logging.md) |
| E-62 | Owner, 2026-12-29: PCI-10A becomes a new independently specified KSPM implementation for managed and self-managed clusters, not a requirement to reproduce ScoutSuite Kubernetes features and rules. Modern security coverage, official SDK with API Discovery, read-only RBAC, shared Piarun components, independent provenance and existing external contracts, quality gates and licensing obligations govern the replacement. This approves requirements only; it does not start implementation or authorize retirement. PCI-10B to PCI-10D remain evaluations. | [Specification](../../../.scratch/pci-10a/spec.md), [ticket 58](../../../.scratch/pci-01r/issues/58-kubernetes-evaluation.md) |
| E-63 | Owner, 2026-12-29: X-78 is repaired. A flow log of a deleted subnet, the deleted security group of a terminated EMR cluster, and an EMR cluster that names several subnets do not make the assessment incomplete | [Ticket 30](../../../.scratch/pci-01r/issues/30-aws-preprocessing.md) |
| E-64 | Owner, 2026-12-29: PCI-10A may be planned, implemented and tested in isolation in parallel with AWS work, on separate explicit assignment, using existing Piarun contracts and an independent branch/worktree. Ticket 49 is not a prerequisite for isolated work and does not depend on ticket 58; it remains mandatory before KSPM integration into main and the default switch. AWS-only artefacts exclude the new KSPM implementation and SDK. Shared integration, acceptance gates, owner switch approval, retirement and license obligations are unchanged. Documentation only; implementation has not started. | [Ticket 49](../../../.scratch/pci-01r/issues/49-aws-gate.md), [ticket 58](../../../.scratch/pci-01r/issues/58-kubernetes-evaluation.md), [PCI-10A](../../../.scratch/pci-10a/spec.md) |
| E-65 | Owner, 2026-12-29: the open disagreements about AWS are repaired, each with a test, and ticket 31 follows. Missing data is no passed check, and a harmless condition makes no assessment incomplete. A larger independent change gets its own ticket. The steps and collectors have no second implementation (E-50) | [Ticket 106](../../../.scratch/pci-01r/issues/106-aws-correctness-repairs.md), [ticket 31](../../../.scratch/pci-01r/issues/31-aws-catalogue-switch.md) |
| E-66 | Owner, 2026-12-29: the last 33 inherited lines of PCI-05 are counted for PCI-11, with the base that all providers share. 24 are names and signatures that this base asks for, 1 is an import, 8 are lines of two address lists. They are not replaced, and the total stays the same | [Ticket 31](../../../.scratch/pci-01r/issues/31-aws-catalogue-switch.md#inherited-lines) |
| E-67 | Owner, 2026-12-29: the results of PCI-05 are accepted and the phase is closed. This starts no other phase and authorizes no scan of a real AWS account | [Acceptance](../../../.scratch/pci-05/spec.md#acceptance-of-the-phase) |
| E-68 | Owner, 2026-12-29: the [plan for PCI-06](../../../.scratch/pci-06/spec.md) is approved with its seven recommendations. A: of the 36 inherited rules that are not enabled by default, 29 are written anew and 7 retired. B: AWS documentation gives facts and links, CIS only control numbers. C: the older check of policy conditions is repaired, not copied. D: rule files are replaced in place and move to `piarun` once; lines that only the rule format gives do not count there, texts must reach 0. E: titles change, rule IDs stay. F: `s3-bucket-AllUsers-read` becomes "danger" (X-13), and X-48 is repaired. G: specifier, writer and checker are separate, and an old rule goes with the commit that replaces it | [Decisions](../../../.scratch/pci-06/spec.md#decisions-of-the-owner), tickets 32 to 38, [107](../../../.scratch/pci-01r/issues/107-rule-reference.md), [108](../../../.scratch/pci-01r/issues/108-shared-conditions.md) |
| E-69 | Owner, 2026-12-29: the results of PCI-04 were seen, which was its last open point, and [ticket 107](../../../.scratch/pci-01r/issues/107-rule-reference.md) may start | [PCI-04](../../../.scratch/pci-04/spec.md#acceptance-of-the-phase), ticket 107. No later ticket of PCI-06 is started by this |
| E-70 | Owner, 2026-12-29: the writer of the new AWS rules works in an own folder next to the repository, `piarun-rule-writer`, and `AGENTS.md` describes the three roles | [Plan](../../../.scratch/pci-06/spec.md#who-reads-and-who-writes), [ticket 32](../../../.scratch/pci-01r/issues/32-rule-list-and-texts.md), `AGENTS.md` |
| E-71 | Owner, 2026-12-29: the [ten sample rules](../../../.scratch/pci-06/samples.md) are accepted, and the other rules follow their style. All eight level proposals, [L1 to L8](../PCI-06/RULE-LIST.md#questions-for-the-owner-approved), are approved for 50 rule IDs in `default`, `detailed` and `cis-1.2.0`; our own profiles keep their levels. L8 can give accounts more findings of level "danger" | [Rule list](../PCI-06/RULE-LIST.md), [ticket 32](../../../.scratch/pci-01r/issues/32-rule-list-and-texts.md). X-82 to X-86 stay open. No later ticket is started by this |
| E-72 | Owner, 2026-12-30: [ticket 108](../../../.scratch/pci-01r/issues/108-shared-conditions.md) starts, and it repairs the display filter of X-82 in an own commit | Ticket 108. X-83 to X-88 stay open. No later ticket is started by this |
| E-73 | Owner, 2026-12-30: the operator `allowsEveryone` takes a fixed account with any Region for a limit, as in `arn:aws:sns:*:111122223333:*`, but only with `ArnEquals` and `ArnLike`: AWS compares each part of an ARN on its own there. This also holds for the S3 rules. After that, the rules for open policies of SNS, SQS and SES ask this operator (decision C of E-68). The owner has seen for which conditions the answer changes | [Ticket 37](../../../.scratch/pci-01r/issues/37-rules-messaging-compute.md). X-89 to X-91 stay open. No later ticket is started by this |
| E-74 | Owner, 2026-12-30: X-93 and X-94 are repaired. `rds-instance-no-minor-upgrade` judges SQL Server Standard like every other engine, so **accounts can have more findings of level "danger"**. `StorageEncryptionType` is collected, without a new permission, and an instance that a key owned by AWS encrypts is no finding of `rds-instance-storage-not-encrypted` any more | [Disagreements](../PCI-02/DISAGREEMENTS.md) X-93 and X-94, [requirement](../../../.scratch/pci-06/rds-repairs-requirement.md) |
| E-75 | Owner, 2026-12-30: X-95 and X-96 are repaired. The advice for RDS instances without a standby and without automatic minor upgrades follows AWS, also for Aurora. An open bucket policy statement that covers every action of Amazon S3 is one finding, also if it is written in capitals or with `NotAction` | [Disagreements](../PCI-02/DISAGREEMENTS.md) X-95 and X-96, [requirement](../../../.scratch/pci-06/advice-and-actions-requirement.md). X-97 needs an own decision |
| E-76 | Owner, 2026-12-30: the policy for the scan gets `logs:DescribeDeliverySources` and `logs:DescribeDeliveries`, so that X-97 is repaired. Both only list settings, and no content of a log. Without them, `s3-bucket-no-logging` reports as before | [Disagreements](../PCI-02/DISAGREEMENTS.md) X-97, [requirement](../../../.scratch/pci-06/log-delivery-requirement.md), [policy](../../aws-policy/README.md). No other permission is added by this |

Still open, not needed for these phases: **A-10**, which questions a lawyer should see. L-03 and L-04 come first, before reports or images go to customers on a larger scale.

## Azure workstream decision

| ID | Owner decision | Evidence |
| --- | --- | --- |
| PCI-09A-01 | 2026-12-30. Approves the isolated PCI-09A exception and assigns foundation work on a separate `ticket-50` worktree. Offline only. No push or merge. Keep AWS and Kubernetes worktrees untouched. Ticket 49 remains mandatory before integration or default switch. Other Azure scope, credential and transition decisions remain open. | [Authorization](../../../.scratch/pci-09a/authorization.md), [foundation ticket](../../../.scratch/pci-01r/issues/50-azure-foundation.md), [AWS independence gate](../../../.scratch/pci-01r/issues/49-aws-gate.md) |

## Open questions

| ID | Question | Needed for | How to answer |
|---|---|---|---|
| Q-01 | Who uses Kubernetes, Alibaba Cloud, Oracle Cloud and DigitalOcean support? | PCI-10A to PCI-10D | Owner's knowledge; for Kubernetes informs coverage prioritisation, not the replacement decision (E-62); note in a release |
| Q-02 | What happens to the accepted `azure-identity` advisory after 2027-03-31? | PCI-09A comes later than that | **Answered 2026-12-26 (E-56):** fixed by an update, [ticket 62](../../../.scratch/pci-01r/issues/62-azure-identity-advisory.md) |
| Q-03 | How large are real reports, and how does the browser handle them? | Budgets of PCI-07 | [Measured](../PCI-02/BUDGETS.md) up to 6,000 resources; the owner names a typical account size |
| Q-04 | Are the 36 inherited AWS rules that are not enabled by default still wanted? | PCI-06 | **Answered 2026-12-29 (E-68):** 29 are kept and 7 retired, [list](../../../.scratch/pci-06/spec.md#the-36-rules-that-are-not-enabled) |
| Q-05 | How much evidence of independent work is enough for a single maintainer with AI tools? | PCI-12 | Practice in PCI-02 and PCI-03; legal review where doubt remains |
| Q-06 | Do rules collected from CIS and AWS documents carry conditions of those sources? | PCI-06 | **Answered 2026-12-29 (E-68)** for the use in PCI-06, [terms](../../../.scratch/pci-06/spec.md#terms-of-the-sources). Open for a lawyer, with A-10: mappings to CIS control numbers |
| Q-07 | L-01 to L-11 | [Assessment](PCI-01-LICENCE-ASSESSMENT.md#open-questions) | As stated there |
