# PCI-01R — Independent roadmap review and reconciliation

Date: 2026-12-25. Status: done; approved by the owner on 2026-12-25 with [conditions](../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../pci-programme/spec.md). It is authoritative where this document differs.

## Objective

Make the results of [PCI-01](../pci-01/spec.md) consistent, and make the roadmap ready for a decision, before any implementation starts. This is documentation,
planning and reconciliation. No production behaviour, gate, license or provider changes, and PCI-02 does not start.

## Requirements and where they are met

| No. | Requirement of the owner | Charter section | Result |
|---:|---|---|---|
| 1 | Reconcile figures, explain differences, no silent change | Engineering principles | [Reconciliation](../../docs/pci/PCI-01/PCI-01R-RECONCILIATION.md), [metrics](../../docs/pci/PCI-01/PCI-01-METRICS.json) |
| 2 | Minimum provenance governance before PCI-02 creates material | Programme governance | [Ticket 01](issues/01-provenance-governance.md); PCI-03 keeps contracts and full governance |
| 3 | Keep regression coverage; proof before deletion | Engineering principles | [Rule for every phase](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#rules-for-every-phase), [ticket 11](issues/11-coverage-equivalence.md) |
| 4 | PCI-02A for confirmed defects | Engineering principles: correctness | [Phase](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-02a-assessment-correctness-and-data-integrity-stabilisation---effort-m), tickets 12 to 19 |
| 5 | Stable external contracts; internal model apart from formats | Engineering principles: compatibility | [Contracts](../../docs/pci/PCI-01/PCI-01-TARGET-ARCHITECTURE.md#contracts), decisions E-07 to E-09 |
| 6 | Stronger PCI-07 | Engineering principles | [Phase](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-07-reporting---effort-xl), tickets 39 to 46 |
| 7 | Split XL phases | Engineering principles: incremental, reversible | [Tickets](#tickets) for PCI-05, PCI-06, PCI-07, PCI-09A and PCI-09B |
| 8 | AWS Independence Gate after PCI-08, on real artefacts | Final acceptance | [Gate](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#aws-independence-gate---effort-m), [ticket 49](issues/49-aws-gate.md) |
| 9 | AWS first; Azure and Google Cloud strategic; others evaluated; no removal without approval | Engineering principles: provider scope | [Order of work](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#order-of-work), decisions E-02, E-03 |
| 10 | Legal context from primary sources | European software copyright framework | [Law as design context](../../docs/pci/PCI-01/PCI-01-LICENCE-ASSESSMENT.md#eu-and-polish-copyright-law-as-design-context) |
| 11 | Distribution today apart from later autonomy | Licensing and product identity | [Part A and Part B](../../docs/pci/PCI-01/PCI-01-LICENCE-ASSESSMENT.md#part-a-distribution-today), tickets 20 and 21 |
| 12 | Acceptance report agrees with CI, local limits and exclusions | Public repository safety | [Acceptance report](../../docs/pci/PCI-01/PCI-01-ACCEPTANCE-REPORT.md), [evidence](../../docs/pci/PCI-01/PCI-01R-RECONCILIATION.md#ci-evidence) |
| 13 | Similarity, line counts and categories only support a decision | Final acceptance | [Standard](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#independence-standard), [PCI-12](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-12-final-implementation-provenance-and-independence-gate---effort-m) |

Decisions, approvals and open questions: [decision log](../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md). Next phase: [proposed PCI-02 specification](../pci-02/spec.md).

## Conditions for every ticket

They apply to each ticket below and are not repeated there.

- The phase has been approved, and approvals named in the ticket were given. `ready-for-agent` means: approved and not blocked. `needs-triage` means: not
  approved yet, or approved and still blocked by another ticket.
- `AGENTS.md` and the [rules for every phase](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#rules-for-every-phase) apply: offline, synthetic data, no weaker gate, notices stay.
- New independent code and tests meet the [independence standard](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#independence-standard) and have a ledger entry.
- Existing tests stay and pass. A changed expectation is named in the commit.
- One ticket is one branch or a short series of commits that can be reviewed and reverted alone. A ticket that grows beyond its size is split.
- Changed shared code needs the offline checks of AWS, Azure and Google Cloud. The full CI passes before the ticket is `done`.
- Progress, checks and limits are recorded in `MODERNIZATION_PROGRESS.md`.

## Tickets

Sizes: S, M, L are relative. Phases without a table row have no tickets yet: PCI-11, PCI-12 and any work
that follows the evaluations of PCI-10B to PCI-10D. PCI-10A is an independent KSPM implementation and will be decomposed before it starts. E-64 permits its isolated work on the owner's explicit assignment before the AWS gate; integration into `main` and the default switch remain gated. Other phases get tickets with their own specification. When a phase starts, its specification links its tickets here.

| Tickets | Phase | Content |
|---|---|---|
| 01-11 | PCI-02 | [Minimum provenance governance](issues/01-provenance-governance.md); [Contract test harness](issues/02-contract-test-harness.md); [Written description of the external contracts](issues/03-external-contracts.md); [Canonical comparison of two results](issues/04-canonical-comparison.md); [Independent rule cases: IAM and KMS](issues/05-rule-cases-iam-kms.md); [Independent rule cases: network services](issues/06-rule-cases-network.md); [Independent rule cases: storage and databases](issues/07-rule-cases-storage-databases.md); [Independent rule cases: logging, configuration, messaging and certificates](issues/08-rule-cases-logging-messaging.md); [Failure, order and history cases](issues/09-failure-order-history-cases.md); [Budgets for speed, memory and large reports](issues/10-budgets-large-reports.md); [Proof of equal coverage before a test is deleted](issues/11-coverage-equivalence.md) |
| 12-19 | PCI-02A | [D-01: a failing child collector is lost](issues/12-d01-lost-child-failure.md); [D-04: --update drops collection gaps](issues/13-d04-update-keeps-gaps.md); [D-03: a failed write destroys results](issues/14-d03-atomic-results.md); [D-06: order of collected lists depends on timing](issues/15-d06-stable-order.md); [D-02: missing values count as clean](issues/16-d02-missing-values.md); [D-05: identity of items in lists](issues/17-d05-item-identity.md); [D-09: diagnostic values of a deferred provider](issues/18-d09-deferred-provider-values.md); [D-07 and D-08: confirm or close](issues/19-d07-d08-confirm-or-close.md) |
| 20-21 | Distribution, Part A | [Notices for the repository and source distributions](issues/20-notices-repository.md); [Notices in reports and in the package](issues/21-notices-reports-package.md) |
| 22-31 | PCI-05 | [Provider runtime](issues/22-provider-runtime.md); [AWS authentication](issues/23-aws-authentication.md); [Move local AWS modules to the new runtime](issues/24-move-local-aws-modules.md); [AWS collectors: IAM and KMS](issues/25-aws-collectors-iam-kms.md); [AWS collectors: network services](issues/26-aws-collectors-network.md); [AWS collectors: storage and databases](issues/27-aws-collectors-storage-databases.md); [AWS collectors: logging and configuration](issues/28-aws-collectors-logging.md); [AWS collectors: messaging, compute and certificates](issues/29-aws-collectors-messaging-compute.md); [AWS enrichment steps](issues/30-aws-preprocessing.md); [AWS service catalogue and switch](issues/31-aws-catalogue-switch.md) |
| 32-38 | PCI-06 | [Reasoned rule list and guide for texts](issues/32-rule-list-and-texts.md); [AWS rules: IAM and KMS](issues/33-rules-iam-kms.md); [AWS rules: network services](issues/34-rules-network.md); [AWS rules: storage and databases](issues/35-rules-storage-databases.md); [AWS rules: logging and configuration](issues/36-rules-logging.md); [AWS rules: messaging and certificates](issues/37-rules-messaging-compute.md); [AWS rulesets, profiles, conditions and filters](issues/38-rulesets-profiles-filters.md) |
| 39-46 | PCI-07 | [Visual regression gate](issues/39-visual-regression-gate.md); [Results writer and reader](issues/40-results-writer.md); [Viewer: frame, navigation, dashboard](issues/41-viewer-shell.md); [Viewer: resource pages](issues/42-resource-renderer.md); [Viewer: findings and evidence](issues/43-finding-pages.md); [Report server](issues/44-report-server.md); [Exports, comparison and historical reports](issues/45-exports-history.md); [Large reports](issues/46-large-reports.md) |
| 127-128 | PCI-07, parts of ticket 41 | [Our own styles and scripts move](issues/127-own-viewer-files.md); [The old pages work in the new frame](issues/128-bridge-for-old-pages.md) |
| 129 | PCI-07, step 9 of ticket 41 | [Remove the old frame of the report](issues/129-remove-old-frame.md), after the owner's word |
| 130 | PCI-05, correction | [EventBridge and MSK are read](issues/130-eventbridge-and-msk-are-read.md) (X-128) |
| 131 | PCI-03, correction | [The commit that a run by hand compares with](issues/131-base-of-a-run-by-hand.md) |
| 132 | PCI-07, correction of ticket 39 | [The appearance gate fails by chance](issues/132-sticky-header-in-reference-images.md) |
| 47-48 | PCI-08 | [Scan stages and command line](issues/47-scan-application.md); [Two distributions](issues/48-two-distributions.md) |
| 49 | AWS gate | [AWS Independence Gate](issues/49-aws-gate.md); independent of parallel PCI-09A/PCI-10A work, required for AWS-only artifact acceptance, activation and supported-distribution inclusion (inactive source integration per 2027-01-02 decision below) |
| 50-53 | PCI-09A | [Azure: SDK choice, authentication, fixtures](issues/50-azure-foundation.md); [Azure: collectors, part 1](issues/51-azure-collectors-1.md); [Azure: collectors, part 2](issues/52-azure-collectors-2.md); [Azure: rules](issues/53-azure-rules.md). [PCI-09A-01](../pci-09a/authorization.md) approves isolated development on explicit assignment. Inactive source integration follows the 2027-01-02 owner decision below; activation, supported-distribution inclusion and default switch remain gated by 49. |
| 54-57 | PCI-09B | [Google Cloud: SDK choice, authentication, fixtures](issues/54-gcp-foundation.md); [Google Cloud: collectors, part 1](issues/55-gcp-collectors-1.md); [Google Cloud: collectors, part 2](issues/56-gcp-collectors-2.md); [Google Cloud: rules](issues/57-gcp-rules.md) |
| 58 | PCI-10A | [Kubernetes: independent KSPM implementation](issues/58-kubernetes-evaluation.md); [specification](../pci-10a/spec.md); isolated work eligible before ticket 49 (E-64); inactive source integration follows the 2027-01-02 owner decision below; activation, supported-distribution inclusion and switch remain gated by 49 |
| 59 | PCI-10B | [Alibaba Cloud: evaluation](issues/59-aliyun-evaluation.md) |
| 60 | PCI-10C | [Oracle Cloud: evaluation](issues/60-oci-evaluation.md) |
| 61 | PCI-10D | [DigitalOcean: evaluation](issues/61-do-evaluation.md) |
| 63-70 | PCI-02A, found on the way | [D-10: a logged error leaves no gap](issues/63-d10-logged-errors-leave-a-gap.md); [D-11: status of role policies is lost](issues/64-d11-role-policy-status-is-lost.md); [D-12: an unlisted subnet loses the report](issues/65-d12-unlisted-subnet-loses-the-report.md); [D-13: refused details look empty](issues/66-d13-refused-details-look-empty.md); [D-14: a replay loses gaps](issues/67-d14-replay-loses-gaps.md); [D-15: SQLite replay on Windows](issues/68-d15-sqlite-replay-on-windows.md); [D-16: network ranges are read again](issues/69-d16-network-ranges-read-again.md); [D-17: a large report does not open](issues/70-d17-large-report-does-not-open.md) |
| 74-76 | PCI-02A, owner's decision | [D-18: secrets with a prefix](issues/74-d18-secrets-with-a-prefix.md); [D-19: Classic Load Balancer policies](issues/75-d19-classic-load-balancer-policies.md); [D-20: public statements with a condition](issues/76-d20-public-statements-with-a-condition.md) |
| 77-83 | PCI-03 | [Specification](../pci-03/spec.md) with the list of tickets |
| 84-85 | PCI-02A, owner's decision | [D-21: public policy with a conditional Deny](issues/84-d21-public-policy-with-a-conditional-deny.md); [D-22: public policy with a condition](issues/85-d22-public-policy-with-a-condition.md) |
| 86-87 | PCI-02A, owner's decision | [D-23: broad reads of S3](issues/86-d23-broad-reads-of-s3.md); [D-24: split address ranges](issues/87-d24-split-address-ranges.md) |
| 88 | PCI-02A, owner's decision | [D-25: split ranges in the inherited rules](issues/88-d25-split-ranges-in-inherited-rules.md) |
| 89-101 | PCI-04 | [Plan](../pci-04/spec.md) with the list of tickets |
| 71-73 | PCI-03, PCI-07 | Architecture ratchet: [checker](issues/71-ratchet-checker.md), [CI gate](issues/72-ratchet-ci.md), [JavaScript and dependency direction](issues/73-ratchet-javascript.md) |
| 62 | Deadline 2027-03-31 | [Accepted azure-identity advisory](issues/62-azure-identity-advisory.md) |
| 102 | PCI-02A, owner's decision | [D-26: other forms of a policy](issues/102-d26-other-forms-of-a-policy.md) |
| 103 | PCI-02A, owner's decision | [D-27: Google Cloud without projects is a gap](issues/103-d27-no-projects-is-a-gap.md) |
| 104 | PCI-05 | [Record of today's AWS collection](issues/104-collection-reference.md); [plan](../pci-05/spec.md) for tickets 22-31 and 104 |
| 107-108 | PCI-06 | [Record of today's rule outcomes](issues/107-rule-reference.md); [AWS shared conditions and display filters](issues/108-shared-conditions.md); [plan](../pci-06/spec.md) for tickets 32-38, 107 and 108 |
| 105 | PCI-05, owner's decision | [X-40 to X-43: pages that nobody read, and scans without a report](issues/105-collection-repairs.md) |

## Review

Two passes were made with different methods; the results are in the [acceptance report](../../docs/pci/PCI-01/PCI-01-ACCEPTANCE-REPORT.md#review-passes-of-pci-01r).


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
