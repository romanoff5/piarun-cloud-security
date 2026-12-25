# PCI-01 Roadmap to an independent implementation

Status: **waits for the owner's review.** No phase starts before it. The [programme charter](../../../.scratch/pci-programme/spec.md) sets the
direction: complete implementation independence, not only less coupling. No further synchronization with upstream is planned.

**Every PCI specification, ticket, architecture decision and acceptance report links the charter** and says which of its requirements
the phase implements. The [tracker rules](../../agents/issue-tracker.md) repeat this for agents.

## Size

Upstream lines that remain in files to be replaced, from the [inventory](PCI-01-PROVENANCE-INVENTORY.csv):

| Phase | Files | Upstream lines | Share |
|---|---:|---:|---:|
| PCI-02 tests and tools | 83 | 1,922 | 3% |
| PCI-04 engine | 10 | 1,210 | 2% |
| PCI-05 AWS adapter and provider runtime | 185 | 6,998 | 12% |
| PCI-06 AWS rules | 168 | 9,003 | 15% |
| PCI-07 reporting | 127 | 6,050 | 10% |
| PCI-08 application and packaging | 31 | 1,095 | 2% |
| PCI-09 Azure and GCP | 475 | 17,786 | 30% |
| PCI-10 four other providers | 416 | 15,380 | 26% |
| PCI-11 last documents | 2 | 46 | 0% |
| Total | 1,497 | 59,490 | 100% |

**After PCI-08, a product for AWS only could be free of inherited code. That needs 44% of the replacement work by lines.** The other 56% belongs
to six providers whose real use is not known here. Lines measure size, not difficulty: PCI-04 is small and hard.

## Independence standard

The charter does not accept renaming, translation, formatting, mechanical refactoring, changed-line percentages or AI rewrites as proof. A
component is accepted as independent when all of these are true:

1. **Sources.** It was specified from official documentation, standards, product requirements and synthetic tests. The sources are listed.
2. **Not derived.** It was written from those sources, not by transforming the inherited implementation.
3. **Record.** A ledger entry has component, sources, design decisions, author or tool, reviewer, date, commit, and **whether the implementer had
   seen the inherited code**.
4. **No dependency.** It imports nothing inherited and has no copied text, template or test.
5. **Similarity check.** The provenance tool finds no notable correspondence. Every hit is explained, for example as prescribed by an SDK, or
   rewritten.
6. **Behaviour.** The contract tests pass.

**Separation of roles is an option that gives stronger evidence. It is not required.** Earlier exposure does not forbid independent
development, but it makes point 3 more important. Recommended use:

| Material | Evidence |
|---|---|
| Much free expression: rule texts, templates, viewer, conditions | Separated: implementer or AI session gets only the specification and contract tests |
| Mostly fixed by an SDK, a standard or the function | Ordinary development with a complete ledger entry |

The session that did PCI-01 has read the inherited code. It can write requirements and reviews; for the first group, use a new session.
**P4 code** is kept, as the charter asks, after a check of points 3 to 5. Do not rewrite it without a reason.

## Phases

```mermaid
flowchart LR
    P2[PCI-02 Safety net] --> P3[PCI-03 Governance and contracts]
    P3 --> P4[PCI-04 Engine]
    P3 --> P5[PCI-05 Runtime and AWS]
    P4 --> P6[PCI-06 AWS rules]
    P5 --> P6
    P4 --> P7[PCI-07 Reporting]
    P5 --> P8[PCI-08 Application]
    P6 --> P8
    P7 --> P8
    P8 --> P9[PCI-09 Azure and GCP]
    P8 --> P10[PCI-10 Other providers]
    P9 --> P11[PCI-11 Retirement]
    P10 --> P11
    P11 --> P12[PCI-12 Verification]
```

Every phase keeps the read-only and offline rules, the gates, `GPL-2.0-only` and all notices. Effort is relative.

### PCI-02 Regression safety net - effort M, risk low

- **Objective:** prove behaviour without knowing the implementation.
- **Scope:** the eight points of the [readiness document](PCI-01-REGRESSION-READINESS.md#what-is-needed-before-the-first-replacement-pci-02);
  replacement of the inherited tests. **Not in scope:** changes to production code.
- **Prerequisites:** none.
- **Acceptance:** contract tests run through an adapter and pass on today's product; the default AWS rules have the four cases; D-01 to D-05 are
  recorded; CI stays green.
- **Risk:** expected results copied from the old product. Review their sources.
- **Benefit:** also useful if the programme stops here.

### PCI-03 Independence governance and contracts - effort M, risk low

- **Objective:** make independence verifiable before the first line is replaced.
- **Scope:** decisions on L-06, L-07 and L-08, with legal review where doubt remains; ledger; ratchet and import checks in CI; `piarun` package with model and schema 2; rule format;
  provider contract; review of the 50 local modules without inherited imports. **Not in scope:** engine or collectors.
- **Prerequisites:** PCI-02; the owner's decision on the repository (option B or C).
- **Tests:** schema validation, conversion of schema 1 to 2 and back, a deliberate violation fails each check.
- **Acceptance:** a reviewer can trace a sample component from source to commit; no change in scan results.
- **Risk:** contracts that copy the old structure. Start from requirements, not from today's dictionaries.
- **Benefit:** later work cannot lose its value for lack of records.

### PCI-04 Assessment engine - effort L, risk high

- **Objective:** replace C09 and move C10.
- **Scope:** rule loading, evaluation, aggregation, exceptions, evidence policies split by service. **Not in scope:** new rules.
- **Prerequisites:** PCI-02, PCI-03.
- **Tests:** canonical comparison of both engines for all rules of all providers; property tests for order and missing values; time budget.
- **Acceptance:** every difference is approved or fixed; errors never become a clean result; the old engine can be selected.
- **Risk:** hidden meaning in old conditions. **Benefit:** removes D-02 and D-05, the main sources of false clean results.

### PCI-05 Provider runtime and AWS adapter - effort XL, risk high

- **Objective:** replace C03, C04, C06 and the inherited part of C05; move C13.
- **Scope:** runtime first, then authentication, then one service at a time. **Not in scope:** new AWS services, new permissions.
- **Prerequisites:** PCI-03. It can run beside PCI-04.
- **Tests:** recorded synthetic responses with paging, denial, throttling and partial data; every credential source mocked; coverage matrix equal.
- **Acceptance:** no AWS module imports inherited code; same inventory and gaps; the IAM policy did not grow. A scan of a named test account needs
  separate approval.
- **Risk:** missing resources. **Benefit:** removes D-01, D-04 and D-06, and frees 89 local modules.

### PCI-06 AWS rules and compliance - effort XL, risk medium

- **Objective:** replace 166 inherited rule, ruleset and condition files of AWS and review 199 local ones.
- **Scope:** requirement, condition, texts, remediation, references and mappings from public sources. **Not in scope:** more coverage than today.
- **Prerequisites:** PCI-04; PCI-05 for the service concerned.
- **Tests:** four cases for each rule; list of every changed judgement; alias table for IDs.
- **Acceptance:** no inherited text or condition left; no lost detection without approval.
- **Risk:** paraphrased texts are not independent; write from the requirement. **Benefit:** maintained remediation for all rules.

### PCI-07 Reporting - effort L, risk medium

- **Objective:** replace C14, C15 and C16.
- **Scope:** writer, server, viewer, templates; the present design system stays the visual specification. **Not in scope:** redesign, PDF, DOCX.
- **Prerequisites:** PCI-04 for the schema.
- **Tests:** escaping, browser, offline and both formats; every field visible today is visible; old reports open.
- **Acceptance:** a report has no inherited script, style or template; a failed write leaves the previous file intact.
- **Risk:** lost details in service pages. **Benefit:** removes D-03 and D-08 and settles L-03 for new reports.

### PCI-08 Application and packaging - effort L, risk medium

- **Objective:** replace C01, C02 and C19.
- **Scope:** stages, command line, provider extras, containers, install scripts, own names for package, commands and files.
  **Not in scope:** hosted service.
- **Prerequisites:** PCI-05, PCI-06, PCI-07.
- **Tests:** flags and exit codes, cancellation, installed wheel, rollback of an installation.
- **Acceptance:** an AWS scan runs from `piarun` with no inherited module loaded.
- **Benefit:** first independent product for AWS. **Decision point for the owner:** continue with other providers or stop there.

### PCI-09 Azure and GCP - effort XL, risk high

- **Objective:** replace C07 and their part of C12.
- **Scope:** new adapters on supported SDKs, rules with four outcomes. **Not in scope:** parity with rules nobody needs.
- **Prerequisites:** PCI-08; the owner lifts the present deferral; test fixtures for each service.
- **Tests:** as PCI-05 and PCI-06. **Acceptance:** as PCI-05 and PCI-06 for each provider.
- **Risk:** large SDK changes, few tests. **Benefit:** removes unmaintained packages and the accepted advisory.

### PCI-10 Kubernetes, Alibaba Cloud, Oracle Cloud, DigitalOcean - effort XL to replace, S to remove

- **Objective:** no inherited adapter is left.
- **Scope:** the owner decides for each provider: replace or remove with notice. **Prerequisites:** PCI-08; Kubernetes on GKE, EKS and AKS after
  PCI-09 for shared authentication.
- **Tests and acceptance:** as PCI-09 for a replaced provider; clear error and last supporting release for a removed one.
- **Risk:** removing something that is used. **Benefit:** 26% of the inherited lines.

### PCI-11 Legacy retirement - effort M, risk medium

- **Objective:** delete the `ScoutSuite` package, the bridge, old names and old documents.
- **Prerequisites:** all replacements were the default for one release. **Not in scope:** the reader for old reports, if still needed.
- **Tests:** full suite, installation, old reports and exceptions.
- **Acceptance:** no inherited file in the tree except license and notices; the last release with inherited code stays available as rollback.
- **Risk:** scripts that use old names. **Benefit:** one product to maintain.

### PCI-12 Implementation provenance and independence verification - effort M, risk low

- **Objective:** answer two separate questions with evidence, and accept the programme.
  1. **Technical independence:** is any inherited implementation left?
  2. **Licensing autonomy:** do the rights in all remaining material let the owner choose a license?
- **Scope:** new run of the provenance audit against the reference and upstream `develop`; similarity search over code, rules, texts, templates,
  tests and assets with thresholds set beforehand; check of every ledger entry; contribution rights; dependencies, assets and their duties; search of
  the built wheel and of a generated report for inherited parts and unneeded old names; full regression and performance comparison with the last
  transitional release.
- **Reviewer:** preferably not the author of the replacements; a lawyer where uncertainty warrants it.
- **Acceptance of question 1:** 0 files in P1, P2, P3 and P7 except required notices; every similarity hit explained; every component meets the
  standard above; no runtime or update dependency; behaviour preserved or improved; one product identity. A failed point sends the component back
  to its phase.
- **Acceptance of question 2:** a written result, "supportable", "not supportable" or "open", with every unresolved right named. "Open" does not
  undo question 1. Neither answer may rest on similarity numbers alone.
- **Not in scope:** a license change, removal of required notices, or a rewrite of the Git history. The owner may keep the GPL. Older versions
  keep their license in every case.
- **Benefit:** a claim that others can check.

## Next phase

**PCI-02, after the owner's review of this roadmap.** It changes no production code, needs no legal answer, and every later phase depends on it.
L-06 to L-08 can be clarified at the same time.

## Relation to the improvement plan

The [improvement plan](../../modernization/IMPROVEMENT_PLAN_2026-12.md) stays valid. Splitting `rule_evidence.py` (P6-G) belongs to PCI-04. Its open question about
upstream `develop` is settled by the charter: do not merge it. New AWS services should not extend inherited files after PCI-03. The deferral of Azure and GCP stays in force until the owner starts PCI-09.
