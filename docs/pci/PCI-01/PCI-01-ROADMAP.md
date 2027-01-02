# PCI roadmap to an independent implementation

Revision 2, 2026-12-25 ([PCI-01R](../../../.scratch/pci-01r/spec.md)). Status: **approved by the owner on 2026-12-25**, with
[conditions](PCI-01R-DECISION-LOG.md#approvals-needed). PCI-02 and PCI-02A are done; PCI-03 started on 2026-12-25.

The [programme charter](../../../.scratch/pci-programme/spec.md) sets the direction. The owner supports the incremental strategy and a separate
`piarun` package in this repository. Every PCI specification, ticket, architecture decision and acceptance report links the charter and names the
requirements that it implements. No further synchronization with upstream is planned.

What changed since revision 1 and why is in the [decision log](PCI-01R-DECISION-LOG.md). Counting rules are in the
[reconciliation](PCI-01R-RECONCILIATION.md).

## Order of work

```mermaid
flowchart TD
    G[PCI-02 ticket 01: minimum governance] --> S[PCI-02 Safety net]
    G --> A[PCI-02A Stabilisation of today's product]
    S --> C[PCI-03 Contracts and full governance]
    A --> C
    C --> E[PCI-04 Engine]
    C --> W[PCI-05 Runtime and AWS adapter]
    E --> R[PCI-06 AWS rules]
    W --> R
    E --> V[PCI-07 Reporting]
    W --> P[PCI-08 Application and packaging]
    R --> P
    V --> P
    P --> I{{AWS Independence Gate}}
    I --> AZ[PCI-09A Azure]
    I --> GC[PCI-09B Google Cloud]
    E --> KD[PCI-10A isolated KSPM development]
    KD --> KS[PCI-10A integration and switch]
    I --> KS
    I --> K[PCI-10B-D evaluation of three providers]
    AZ --> L[PCI-11 Retirement]
    GC --> L
    KS --> L
    K --> L
    L --> F{{PCI-12 Final gate}}
```

AWS comes first. Azure and Google Cloud are strategic future providers: their present adapters stay and stay frozen until PCI-09A and PCI-09B
replace them. Kubernetes is a separate KSPM capability, independently implemented from modern requirements (E-62); Alibaba Cloud, Oracle Cloud
and DigitalOcean are evaluated one by one. **No provider is removed without explicit approval of the owner.**
E-64 allows PCI-10A isolated work in parallel after the engine foundation, on the owner's explicit assignment; AWS-only artefacts and the AWS gate remain independent of it. The gate must
pass before the KSPM replacement is integrated into `main` or switched by the owner.

## Size

Files that contain upstream-derived content or have uncertain origin, from the [metrics](PCI-01-METRICS.json). These are lines in *all* scopes that must
be replaced or resolved; the 58,107 lines in the [analysis](PCI-01-PROVENANCE-ANALYSIS.md#result) are production only.

| Phase | Files | Upstream lines | Share | Effort | Risk |
|---|---:|---:|---:|---|---|
| PCI-02 inherited tests, tools, CI files | 83 | 1,923 | 3.2% | L | Low |
| PCI-02A stabilisation | - | - | - | M | Medium |
| PCI-03 contracts and governance | - | - | - | M | Low |
| PCI-04 engine | 10 | 1,210 | 2.0% | L | High |
| PCI-05 provider runtime, AWS adapter | 185 | 7,036 | 11.7% | XL | High |
| PCI-06 AWS rules | 167 | 9,355 | 15.6% | XL | Medium |
| PCI-07 reporting | 127 | 6,056 | 10.1% | XL | Medium |
| PCI-08 application, packaging | 31 | 1,100 | 1.8% | L | Medium |
| **Up to the AWS gate** | **603** | **26,680** | **44.5%** | | |
| PCI-09A Azure | 228 | 8,650 | 14.4% | XL | High |
| PCI-09B Google Cloud | 247 | 9,136 | 15.3% | XL | High |
| PCI-10A independent Kubernetes KSPM | 223 | 10,575 | 17.7% | XL | High |
| PCI-10B Alibaba Cloud | 77 | 2,045 | 3.4% | M | Medium |
| PCI-10C Oracle Cloud | 45 | 990 | 1.7% | M | Medium |
| PCI-10D DigitalOcean | 71 | 1,770 | 3.0% | M | Medium |
| PCI-11 retirement, last documents | 2 | 46 | 0.1% | M | Medium |
| PCI-12 final gate | - | - | - | M | Low |
| **Total** | **1,496** | **59,892** | **100%** | | |

The 83 files of PCI-02 are assigned to the phase that writes the contract tests. Each file is removed later, together with the component it tests and after the proof of
equal coverage; those of AWS and shared code before the AWS gate.

Lines measure historical inherited scope, not difficulty or the size of replacement code. PCI-04 is small and hard. PCI-10A's effort is reclassified for a new independent implementation;
its baseline line count does not change. Effort is relative; no calendar time is given because there is no basis for it.

XL phases are split into [tickets](../../../.scratch/pci-01r/issues/) that can be reviewed and reverted one at a time.

## Independence standard

The charter does not accept renaming, translation, formatting, mechanical refactoring, changed-line percentages or AI rewrites as proof.

**Deciding evidence.** A component is accepted as independent only when a reviewer confirms all of these:

1. **Sources.** It was specified from official documentation, standards, product requirements and synthetic tests. The sources are listed.
2. **Not derived.** It was written from those sources, not by transforming the inherited implementation.
3. **Record.** A ledger entry has component, sources, design decisions, author or tool, reviewer, date, commit, and whether the implementer had seen
   the inherited code.
4. **No dependency.** It imports nothing inherited and contains no copied text, template, fixture or test.
5. **Behaviour.** The contract tests pass.

**Supporting evidence.** Similarity scores, line counts and the categories P1 to P7. A high score is a reason to look and to explain. A low score proves
nothing: neither origin, nor ownership, nor freedom to choose a license.

**Separation of roles is an option that gives stronger evidence. It is not required.** Recommended use:

| Material | Evidence |
|---|---|
| Much free expression: rule texts, templates, viewer, conditions | Separated: implementer or AI session gets only the specification and contract tests |
| Data formats and readers | Specified from observed files, not from the source that writes them. [Reason](PCI-01-LICENCE-ASSESSMENT.md#eu-and-polish-copyright-law-as-design-context) |
| Mostly fixed by an SDK, a standard or the function | Ordinary development with a complete ledger entry |

Sessions that have read the inherited code, including those of PCI-01 and PCI-01R, can write requirements and reviews; for the first two rows use new
ones. **P4 code** is kept, as the charter asks, after a check of points 1 to 5.

## Rules for every phase

- Read-only, offline and security rules of `AGENTS.md` stay. No gate is weakened. Releases stay `GPL-2.0-only` with all notices.
- **No test is deleted before its replacement has shown at least the same coverage.** The proof is: the new test fails for every fault that the old
  one was shown to catch, on the same inputs, and the list is in the ticket. Until then both run.
- **External contracts stay stable**: results schema 1, rule IDs, exception files, exit codes, flags. See [contracts](PCI-01-TARGET-ARCHITECTURE.md#contracts).
- Old and new run side by side on synthetic data before a switch; the way back stays for one release.
- Inherited lines per phase may only go down after PCI-03. This is a progress indicator, not a proof.

## Phases

### PCI-02 Regression safety net - effort L

- **Status:** done on 2026-12-25, [acceptance](../PCI-02/ACCEPTANCE.md); the owner's review is open.
- **Objective:** prove behaviour without knowing the implementation. [Proposed specification](../../../.scratch/pci-02/spec.md).
- **Scope:** first the minimum governance (ledger, source rules, exclusion-safe tools), so that new tests are recorded from the first one. Then contract
  harness, canonical comparison, external contracts, rule cases, failure and history cases, budgets.
- **Exclusions:** production code; deletion of tests; full data contracts, which belong to PCI-03.
- **Prerequisites:** the owner's approval of this roadmap.
- **Acceptance:** contract tests run through an adapter against today's product; the 111 inherited rule files of the default AWS ruleset have
  insecure, secure, unknown and not-applicable cases where they apply; every new test has a ledger entry; existing tests are all still there.
- **Risk:** expected results copied from the product. The reviewer checks the source of each.
- **Benefit:** useful even if the programme stops here.

### PCI-02A Assessment correctness and data integrity stabilisation - effort M

- **Status:** done on 2026-12-25 with D-10 to D-20 in addition, [acceptance](../PCI-02A/ACCEPTANCE.md); the owner's review is open.
- **Objective:** repair confirmed defects now, in today's product, instead of waiting for replacements.
- **Scope:** [D-01 to D-06 and D-09](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity), one ticket each, in this order of priority: lost failures (D-01), lost gaps
  after `--update` (D-04), damaged results file (D-03), stable order (D-06), missing values (D-02), item identity (D-05), and D-09. D-07 and D-08 are
  confirmed or closed.
- **Exclusions:** new features, new rules, restructuring, SDK changes of Azure and Google Cloud.
- **Prerequisites:** the owner's approval; separate approval for the changes marked in the [decision log](PCI-01R-DECISION-LOG.md#approvals-needed). From
  PCI-02 it needs only ticket 01, because its tests are later reused as contract tests. Each ticket brings its own failing test. After ticket 01 both phases can run
  at the same time.
- **Acceptance:** each defect has a test that failed before and passes now; no other result changes in the canonical or golden data; schema 1 stays readable.
- **Risk:** some users will see "incomplete" where they saw "passed". That is the purpose, and it is announced in the progress notes.
- **Benefit:** fewer false clean results for all providers years before their replacement.
- **Note:** repairs in inherited files are maintenance under the GPL. They do not make these files independent.

### PCI-03 Contracts and full governance - effort M

- **Status:** started on 2026-12-25, [specification](../../../.scratch/pci-03/spec.md).
- **Objective:** define what the new product exchanges, before the first replacement.
- **Scope:** typed internal model; provider, engine, rule and report contracts; mapping of the model to results schema 1; decision records in `docs/adr/`;
  CI checks for imports, ledger completeness and falling line counts; review of the 50 local modules without inherited imports. First ticket: the
  [architecture ratchet](../PCI-02/ARCHITECTURE-RATCHET.md) (tickets 71 and 72), so that new code of this phase is already checked by it.
- **Exclusions:** engine, collectors, a new external schema.
- **Prerequisites:** PCI-02; PCI-02A, or a list of its open defects.
- **Tests:** round trip from model to schema 1; a deliberate violation fails each new check.
- **Acceptance:** a reviewer traces one sample component from source to commit; scan results are unchanged.
- **Risk:** contracts that copy today's dictionaries. Start from requirements.

### PCI-04 Assessment engine - effort L

- **Objective:** replace C09 and move C10.
- **Scope:** rule loading, evaluation, aggregation, exceptions; evidence policies split by service (P6-G). **Exclusions:** new rules, new IDs.
- **Prerequisites:** PCI-03.
- **Tests:** canonical comparison of both engines over all rules of all providers; order and missing values; time budget.
- **Acceptance:** every difference is approved or repaired; an error never becomes a clean result; the old engine can be selected.
- **Risk:** hidden meaning in old conditions. **Benefit:** unknown becomes a real outcome for every rule.
- **Plan:** [specification](../../../.scratch/pci-04/spec.md) with tickets 89 to 101. Started on 2026-12-26.

### PCI-05 Provider runtime and AWS adapter - effort XL

- **Objective:** replace C03, C04, C06 and the inherited part of C05; move C13.
- **Scope:** runtime, authentication, then groups of services, then preprocessing. **Exclusions:** new AWS services, new permissions.
- **Prerequisites:** PCI-03. It can run beside PCI-04.
- **Tests:** synthetic responses with paging, denial, throttling and partial data; every credential source mocked; same coverage matrix.
- **Acceptance:** no AWS module imports inherited code; same inventory and gaps; the IAM policy did not grow. A scan of a named test account needs separate
  approval.
- **Risk:** missing resources. **Benefit:** 89 local modules lose their inherited imports.

### PCI-06 AWS rules and compliance - effort XL

- **Objective:** replace 147 inherited rule files (111 in the default ruleset, 36 not), 4 rulesets and 15 condition or filter files; resolve 1 uncertain
  ruleset; check 200 local files.
- **Scope:** requirement, condition, texts, remediation, references and mappings from public sources. **Rule IDs stay.**
- **Exclusions:** more coverage than today. **Prerequisites:** PCI-04; PCI-05 for the service concerned.
- **Tests:** four cases for each rule; list of every changed judgement.
- **Acceptance:** no inherited text or condition left; no lost detection without approval.
- **Risk:** paraphrase instead of new text. Write from the requirement in a separate session.

### PCI-07 Reporting - effort XL

**Accepted on 2027-01-02 (E-121), see the [acceptance](../PCI-07/ACCEPTANCE.md).**

- **Objective:** replace C14, C15 and C16, and keep what users have today.
- **Scope:** writer, server, viewer shell, resource and finding pages, exports. The [design system](../../design/DESIGN_SYSTEM.md) is the visual specification.
- **Exclusions:** redesign, PDF, DOCX, new external schema.
- **Prerequisites:** PCI-04.
- **Tests and acceptance:**

| Area | Required |
|---|---|
| Visual regression | Reference images of all views in both themes at 1440, 768 and 390 pixels, compared in CI on one fixed browser. A difference needs an approved new image. Today's screenshots are only a review aid |
| Design system | Contrast, names, target sizes, overflow, print and keyboard checks pass unchanged |
| Evidence completeness | Every field of the results that is visible today is visible in the new report, checked by a field list for each AWS resource type. Reports of other providers keep their present pages until PCI-09A to PCI-10D |
| Large reports | Budgets for 1,500 and 6,000 resources: opening, search, one finding with all items, memory. Lists are paged, never cut. Today's viewer was not measured |
| Offline | No request except to the report's own files; both `file://` and the loopback server |
| Historical reports | Schema 0 and 1, JavaScript and SQLite, with exceptions, open and show the same findings |
| Security | Hostile values in every field; the present XSS gate stays |
| Failure | A failed write leaves the previous files intact |

- **Risk:** lost details on service pages. **Rollback:** the old renderer reads the same schema 1 file.

### PCI-08 Application and packaging - effort L

- **Objective:** replace C01, C02 and C19.
- **Scope:** stages, command line, independent package and commands, containers and install scripts for one independent distribution. Initially AWS only; Azure and Kubernetes follow ticket 49 and their own gates. No legacy provider runtime or compatibility distribution.
- **Tests:** flags, exit codes, cancellation, installation, rollback, and exclusion of inherited runtime.
- **Acceptance:** AWS scans run with only `piarun` installed; unsupported providers are not registered or advertised as available.
- **Risk:** scripts that use internals.

### AWS Independence Gate - effort M

- **Objective:** decide whether the AWS product, as it is delivered, contains inherited implementation. Runtime imports are only one of the checks.
- **Checked artefacts:** built from one commit in a clean environment:

| Artefact | Checks |
|---|---|
| Wheel | Every file, also inside archives; metadata, entry points; no file of another provider's inherited adapter |
| Source distribution | The same, plus tests, tools, container files and documents. It contains only those of `piarun` |
| Container image | Layers, installed packages, their licenses, base image, notices |
| Generated report | JavaScript and SQLite: scripts, styles, templates, texts, embedded licenses |
| Bundled assets | Origin, license, hash |
| Dependencies | Resolved list, licenses, advisories |
| Notices | All that apply are present; none that applies was removed |

- **Method:** every file has a ledger entry or is named third-party material. Each file is compared with the upstream reference. A reviewer examines all hits
  and a sample of files without hits. Then the installed artefact runs a synthetic scan in an environment without `ScoutSuite`.
- **Result:** pass or fail for each artefact, with the list of findings. A failure returns to its phase.
- **Not decided here:** the repository and its history may still contain inherited code. Licensing autonomy is decided in PCI-12.
- **Parallel KSPM work (E-64):** the AWS gate neither waits for ticket 58 nor includes the unmerged replacement or its SDK in AWS-only artefacts. A pass is required for subsequent KSPM integration into `main` and the default switch.
- **Then the owner decides** on the order of PCI-09A, PCI-09B and PCI-10 integration; isolated PCI-10A work may already be underway under E-64.

### PCI-09A Azure and PCI-09B Google Cloud - effort XL each

- **Objective:** independent adapters and rules for two strategic providers. **Exclusions:** removal of the present adapters before parity is shown.
- **Prerequisites:** AWS gate; the owner ends the deferral for the provider; synthetic fixtures for each service.
- **Scope and tests:** as PCI-05 and PCI-06, on supported SDKs. **Acceptance:** as PCI-05 and PCI-06, then the checks of the AWS gate for the provider's distribution.
  **Mandatory for PCI-09B (X-01, E-102):** the rules about public buckets judge the effective Public Access Prevention, also if it is inherited, and say UNKNOWN if the evidence for it is not available, see [ticket 57](../../../.scratch/pci-01r/issues/57-gcp-rules.md#mandatory-effective-public-access-prevention-x-01).
- **Risk:** large SDK changes, few tests today (4 test files name Azure code, 3 Google Cloud code). **Benefit:** ends the use of unmaintained packages and the
  accepted advisory. The advisory runs out on 2027-03-31, so the owner may have to decide on it earlier.

### PCI-10A Independent Kubernetes Security Posture Management - effort XL

- **Objective:** build a new independent KSPM capability for managed and self-managed clusters, not a feature-by-feature rewrite of ScoutSuite. Kubernetes is an orchestration platform, not a cloud provider.
- **Scope:** current official Kubernetes SDK, API Discovery, version-aware read-only collection, modern security rules and evidence, using the Piarun model, Assessment Engine and reporting.
  Preserve independently authored components and existing external contracts; review legacy rule dispositions and approve any incompatible migration. Cloud control-plane checks stay with the cloud adapters.
- **Prerequisites for isolated work:** existing Piarun contracts and Assessment Engine foundation, owner's explicit instruction to start; decompose the approved [specification](../../../.scratch/pci-10a/spec.md) into tickets before implementation. Work in a separate branch/worktree, without AWS adapter dependencies or uncoordinated shared changes.
- **Prerequisites for integration and switch:** AWS Independence Gate, reconciliation with current `main`, all existing acceptance gates and explicit owner approval of the switch.
- **Acceptance:** versioned modern security coverage and permissions matrices, synthetic four-outcome and compatibility tests, existing quality gates, independent provenance, owner-approved switch and rollback.
  Exact parity with inherited Kubernetes rule results is not the target; no legacy capability is silently removed. Preserve license/notice obligations.
- **Plan:** [ticket 58](../../../.scratch/pci-01r/issues/58-kubernetes-evaluation.md), decisions E-62 and E-64. Requirements and parallel development approved; implementation not started.

### PCI-10B Alibaba Cloud, PCI-10C Oracle Cloud, PCI-10D DigitalOcean

- **Objective:** a decision for each provider, based on evaluation: independently implement when prioritised; otherwise remain unsupported.
- **Scope of the evaluation:** use, demand, SDK state, quality of present results, cost. No test covers these adapters today.
- **Prerequisites:** AWS gate for the work; the evaluation can start earlier.
- **Acceptance:** written decision of the owner. A replacement follows PCI-05 and PCI-06. Retirement needs explicit approval, a notice and a last supporting release.

### PCI-11 Legacy retirement - effort M

- **Objective:** remove the `ScoutSuite` package, the bridge and old internal names once nothing needs them.
- **Prerequisites:** replacements were the default for one release; PCI-09A, PCI-09B decided and done; PCI-10A KSPM replacement accepted and switched; decisions for PCI-10B to PCI-10D.
- **Exclusions:** results schema 1, rule IDs, exception files and their readers stay as external contracts.
- **Tests:** full suite, installation, old reports and exceptions. **Acceptance:** no inherited file in the tree except license and notices.
- **Rollback:** the last release with inherited code stays available.
- **From PCI-07 (E-120):** [ticket 129](../../../.scratch/pci-01r/issues/129-remove-old-frame.md), the removal of the former frame of the report.
- **From ticket 42 (E-119):** its step 10, the removal of the former templates of the report. The display filters and the pages of the other providers have to be replaced or retired first.

### PCI-12 Final implementation provenance and independence gate - effort M

- **Two separate questions:**
  1. **Technical independence:** is any inherited implementation left in the product and its artefacts?
  2. **Licensing autonomy:** do the rights in everything that remains let the owner choose a license?
- **Evidence for question 1:** a file for each component with the deciding evidence above; the artefact checks of the AWS gate for all distributions; an adversarial
  review in which someone tries to show derivation; samples of components traced back to their sources. The provenance and similarity tools support this and
  decide nothing.
- **Evidence for question 2:** who wrote each part and under which terms (owner, others, AI tools); all third-party packages, assets, texts and fixtures; the open
  questions L-01 to L-11; duties of earlier distributions.
- **Reviewer:** not the author of the component examined. A lawyer where uncertainty warrants it.
- **Result of each question:** supported, not supported, or open, with every gap named. "Zero inherited files" or a low score alone gives the result "open".
- **Also:** behaviour and performance compared with the last transitional release; one product identity; no unneeded old names.
- **Not in scope:** a license change, removal of required notices, a rewrite of the Git history. The owner may keep the GPL. Older versions keep their license.

## Next step

**PCI-02 and PCI-02A are done. PCI-03 is accepted ([results](../PCI-03/ACCEPTANCE.md), [verification](../PCI-03/VERIFICATION.md)). [PCI-04](../../../.scratch/pci-04/spec.md) and [PCI-05](../../../.scratch/pci-05/spec.md#acceptance-of-the-phase) are done. [PCI-06](../../../.scratch/pci-06/spec.md) is planned and approved (E-68). Its first ticket, 107, is done; no rule has changed yet.** X-08, X-10, X-12 and X-19 to X-23 are repaired. Still to decide: the other
[disagreements](../PCI-02/DISAGREEMENTS.md).

## Relation to the improvement plan

The [improvement plan](../../modernization/IMPROVEMENT_PLAN_2026-12.md) stays valid. P6-G (split of `rule_evidence.py`) belongs to PCI-04. The question about upstream
`develop` is settled by the charter: do not merge it. After PCI-03, new AWS services should not extend inherited files. The deferral of Azure and Google Cloud
stays in force until the owner ends it.


## PCI-10A split-ticket execution plan (2026-12-29)

The owner-approved planning decomposition is recorded in the [16-ticket execution plan](../../../.scratch/pci-10a/execution-plan.md). Ticket 58 is the parent; the split fulfils the pre-implementation decomposition requirement. Implementation has not started. E-64 isolation, ticket 49 integration gate and separate owner switch approval remain unchanged.


## Owner decision — Single Independent Distribution (2027-01-01)

The owner supersedes the former two-distribution and legacy-provider availability requirements. AWS, Azure and Kubernetes are the target supported platforms; GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are planned, not supported in the target distribution. Preserve current working code until the relevant replacement and retirement gates pass. Do not remove historical report data compatibility, mandatory notices, provenance records or existing acceptance gates. Keep any optional upstream reference checkout outside the tracked source tree or under ignored `/.reference/scoutsuite/`; never package, import or commit it. Existing tracked inherited files require explicit removal after dependency and test migration; ignore rules alone do not untrack them. No history rewrite. See tickets 47–49 and the programme charter.


## Owner decision — PCI-11 and PCI-12 finalisation (2027-01-01)

### PCI-11 — Legacy retirement and repository cleanup

After the applicable AWS, Azure and Kubernetes acceptance gates, inventory and remove tracked inherited runtime, unused provider adapters, obsolete assets, bridges, dependencies and optional upstream branding. Retain historical report data compatibility, required notices and provenance evidence. Optional upstream reference checkouts must remain outside Git and all distribution artifacts. Verify clean installation, rollback, artifact inventories, regression gates and absence of inherited runtime imports. Do not rewrite Git history in PCI-11.

### PCI-12 — Repository identity, provenance and history finalisation

After PCI-11 and combined distribution independence verification, prepare a separately reviewable clean-baseline proposal. Preserve a secure archival copy of the existing history, provenance ledger, contribution and licence records, acceptance evidence and commit mappings. Assess mandatory notices and licensing autonomy separately; do not remove legally required attribution. Inventory active branches, worktrees, tags, issues, links and rollback requirements. Validate the proposed clean tree in a disposable repository, including artifact equivalence and all mandatory gates. Obtain explicit owner approval of the exact archive, migration and publication plan before any history rewrite, force push, repository replacement or deletion. Preserve the product identity and repository name where feasible. A clean history is optional and is not evidence of independent authorship. No destructive operation is authorised by this planning decision.


### Mandatory PCI-12 acceptance gate — Zero Upstream References (owner decision, 2027-01-01)

The final product must use exclusively independently authored implementation and approved third-party components, with Piarun Cloud Security as its sole product identity. The target is zero non-mandatory Scout Suite references in the active repository, public product documentation, UI, CLI, package/module names, imports, entry points, paths, assets, metadata, dependency declarations and distributed artifacts. No inherited runtime, compatibility distribution or upstream update dependency is permitted. Preserve historical report data compatibility through independently authored readers; do not silently discard or rename historical evidence.

Before acceptance, inventory and scan the tracked clean-baseline tree, rendered UI/help/docs, wheel, sdist, container filesystem and metadata, dependency graph and representative newly generated reports. Check case-insensitive spelling variants, old package and command names, upstream URLs, branding assets and encoded/archive contents. Verify clean installation and synthetic assessments for AWS, Azure and Kubernetes without inherited modules. Use positive controls to demonstrate detection; review every match, including false positives. Do not treat string absence as proof of independent authorship. Require provenance review and existing security, regression, packaging and provider acceptance gates. Preserve mandatory notices and third-party rights; any unavoidable reference requires a documented legal basis and explicit owner disposition, not a blanket allowlist. Do not claim absolute zero if exceptions remain.

Keep historical provenance, prior source/history and legally necessary evidence in a separate secure archive, not the active product or distributed artifacts unless legally required. The proposed public clean Git baseline must contain no optional upstream references, including commit messages and reachable history. Preserve archive integrity and rollback mapping. Publication, history replacement and any licence or attribution change require separate explicit owner approval after verification. No history rewrite or removal of legally required notices is authorised now. Record gate evidence in the archival acceptance record so the final public baseline need not contain the upstream name merely to describe this gate.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
