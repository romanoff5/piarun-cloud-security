# PCI-06 — AWS rules

Date: 2026-12-29. Status: **approved by the owner on 2026-12-29 with all seven recommendations (E-68)**. Nothing is implemented yet, and no rule, ruleset or code has changed.
Charter: [PCI programme charter](../pci-programme/spec.md). Roadmap: [PCI-06](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-06-aws-rules-and-compliance---effort-xl). Before it: [PCI-05](../pci-05/spec.md#acceptance-of-the-phase), closed by E-67.

## First rule: own rules are not written a second time

E-47. This phase replaces **only what is left of Scout Suite**. Counted at `c1112d05d` with the functions of `tools/pci_inherited_lines.py`, file by file; the sum is the 9,603 lines of the record.
Lines that also stand in the upstream revision are an indicator and no proof.

| Files of PCI-06 | Files | Lines | From Scout Suite | What happens |
|---|---:|---:|---:|---|
| Own rule files | 193 | 4,563 | 253 | **Not rewritten.** The 253 lines are brackets, paths, names of objects and a few addresses |
| Own rulesets and catalogs | 7 | 1,566 | 85 | Not rewritten |
| Inherited rule files, 111 of them changed by us | 147 | 5,771 | 4,509 | Our part stays, the rest is replaced |
| Inherited rulesets: `default`, `detailed`, `cis-1.2.0`, `filters` | 4 | 5,619 | 4,468 | Rebuilt from the rule list; our entries stay |
| Inherited condition files (10) and display filters (5) | 15 | 294 | 288 | Replaced |
| **Together** | **366** | **17,813** | **9,603** | |

**Inside the 147 inherited files.** Our part moves over unchanged: 101 `evidence` blocks, 111 evidence policies, 83 remediations that we added, and everything that we changed (30 conditions, 13 rationales, 7 titles, 2 remediations).
Still as in Scout Suite:

| Part | Files | Lines | Nature |
|---|---:|---:|---|
| Titles, rationales, remediations | 140, 134, 45 | 319 | Free expression. **Few lines, but the main reason for this phase** |
| References | 90 | 324 | A selection of addresses |
| Control numbers of CIS | 45 | 577 | Facts, each in three old versions |
| Conditions | 117 | 2,306 | Mostly given by the fields of AWS and the [rule format](../../docs/pci/RULE-FORMAT.md) |
| Paths, names of arguments and objects, other fields, brackets | 147 | 983 | Given by the external contract |

The 36 files that nobody ever changed are exactly the 36 that the default ruleset does not enable ([decision A](#decisions-of-the-owner)).

## Goal

Every AWS rule has a public source, a reason for its level, and conditions and texts written from a requirement. Rule IDs, arguments, checked items, item names, evidence, exceptions, options and permissions stay. No new coverage.

| Charter | Here |
|---|---|
| Derived from requirements, official documentation, standards | Ticket 32 gives each rule its requirement and source before anybody writes |
| No paraphrase, translation or mechanical refactoring as proof | [Separate writers](#who-reads-and-who-writes) who never see the inherited text |
| Retain independently developed components | The first rule above |
| Preserve or improve correctness and evidence | Every outcome is [compared](#comparison-before-and-after); a lost finding needs approval |
| Maintain evidence of provenance | A ledger entry for each batch |
| Incremental, reversible | One commit for about ten rules, reverted alone |

## Order

| Step | Ticket | Delivers | Blocked by | Way back |
|---|---|---|---|---|
| A. Reference | [107](../pci-01r/issues/107-rule-reference.md), new | Record of today's outcomes, the comparison tool, cases for the inherited rules that have none, the check for copied text | - | Tests only |
| B. List and guide | [32](../pci-01r/issues/32-rule-list-and-texts.md) | List of all 340 rule files with requirement, source and reason for the level; notes on the terms of the sources; writing guide; ten sample rules for the owner to read | 107 | Revert |
| C. Shared parts | [108](../pci-01r/issues/108-shared-conditions.md), new, taken out of ticket 38 | 10 condition files and 5 display filters | 32 | Revert |
| D. Rules | [37](../pci-01r/issues/37-rules-messaging-compute.md) messaging and certificates | 8 files, 215 inherited lines. First, because it is small and has the [policy check](#left-by-earlier-phases) | 108 | Revert one batch |
| | [35](../pci-01r/issues/35-rules-storage-databases.md) storage and databases | 24 files, 553 lines | 37 | Same |
| | [36](../pci-01r/issues/36-rules-logging.md) logging and configuration | 26 files, 816 lines | 37 | Same |
| | [34](../pci-01r/issues/34-rules-network.md) network | 47 files, 1,129 lines | 37 | Same |
| | [33](../pci-01r/issues/33-rules-iam-kms.md) IAM and KMS | 42 files, 1,796 lines. The hardest conditions come last | 37 | Same |
| E. Rulesets and end | [38](../pci-01r/issues/38-rulesets-profiles-filters.md) | 4 rulesets, 1 uncertain ruleset, the move to `piarun`, 5 old helper tools | 33 to 37 | Revert |

```mermaid
flowchart LR
    T107[107 reference] --> T32[32 list, guide, ten samples]
    T32 --> O{{Owner reads the samples}}
    O --> T108[108 shared conditions] --> T37[37 messaging]
    T37 --> D[35, 36, 34, 33 rules]
    D --> T38[38 rulesets and end]
```

**Before the start:** the plan is approved, and the owner has seen the results of [PCI-04](../pci-04/spec.md#acceptance-of-the-phase) (E-69). Ticket 107 is done; its [tools](../../docs/pci/PCI-06/README.md) check every later ticket. Ticket 32 is done: the owner accepted the [samples](samples.md) and eight changes of levels (E-71). Ticket 108 is done, with the repair of X-82 (E-72). Next is ticket 37.

Tickets 33 to 36 touch different files and can run side by side. One after the other is recommended: what one batch teaches goes into the guide.

### Corrections of the tickets

They are in the tickets since the approval, together with the files for 107 and 108. The table shows what the tickets said before. The numbers of files in tickets 33 to 38 were checked and are right.

| Ticket | What it says | What is true now |
|---|---|---|
| 32 to 37 | Blocked by PCI-04 and by collectors of PCI-05 | Those are done. The order above applies |
| 33 to 37 | The files "get independent conditions and texts" | Written before E-47. Our parts in 111 of the files stay |
| 33 to 37 | Comparison "with the inherited rule" | The gate that compared rules went with the old engine ([ticket 100](../pci-01r/issues/100-remove-the-old-evaluation.md)). It compared engines, not two versions of a rule. Ticket 107 builds that from the data in `tests/rule_data` |
| 33 to 38 | Rollback: "Select the former ruleset version" | Does not work. A ruleset only names rule files, and there are no releases. The way back is a revert |
| 33 to 36 | "The rule cases of PCI-02, extended" | There are 158 cases for the 111 enabled files, and none for the other 36. Ticket 107 writes those that are missing before a rule changes |
| 33 | IAM and KMS | Three rules about IAM policies use the shared list of conditions for another question than "is this public?" ([below](#left-by-earlier-phases)) |
| 34 | - | X-05, X-06, X-07, X-09, X-79 and X-81 are repaired. Those answers are the reference, not older ones |
| 38 | Shared conditions at the end | Tickets 33, 34, 35 and 37 need them, so they come first |
| 38 | "1 uncertain ruleset" | It is `aws-security-focused-2026-11`: 39 lines, 16 of them shared. They are names of fields and brackets; ticket 38 records the check |
| 38 | - | Also retires `format_findings.py`, `gen-tests.py`, `sort-ruleset.py`, `update-aws-ips.sh` and `utils.py` in `tools/`, as the [list of inherited tests and tools](../../docs/pci/PCI-02/TEST-RETIREMENT.md) says. They are outside of the 9,603 lines |

## Who reads and who writes

The charter calls this separation an option; the [roadmap](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#independence-standard) recommends it for rule texts, and [governance](../../docs/pci/PROVENANCE-GOVERNANCE.md#ai-tools) asks for sessions without exposure. PCI-05 worked the same way with [requirements](../pci-05/messaging-requirement.md).

| Role | May read | Makes | Must not |
|---|---|---|---|
| **Specifier** | Everything, also the inherited rules | For each rule a requirement as a table: ID, item, arguments, fields and values that make it insecure, what is unknown, source, level. Our own parts are taken out by field and attached | Quote, paraphrase or describe an inherited text, or say how it was worded |
| **Writer** | The requirement, the guide, [RULE-FORMAT.md](../../docs/pci/RULE-FORMAT.md), [GLOSSARY.md](../../GLOSSARY.md), the public sources | Conditions, title, rationale, remediation, references | Open an inherited rule, its history, an old report or another checkout |
| **Checker** | Everything | Comparison, search for copied text, review | Write texts. Tells the writer only the rule ID and "too close" or "outcome differs", never the old text |

- **The writer works in an exported folder** with only the files of that row, without Git history, `ScoutSuite/`, `tests/data/`, `.claude/` and other worktrees. An instruction not to look is weaker than a file that is not there.
- **Search for copied text:** titles, rationales and remediations are compared with *all* upstream rules. Equal sentences, or six equal words in a row that are no name of a service, field or console page, go back to the writer. Passing proves nothing by itself; a hit must be explained or rewritten.
- **Record:** each batch has a ledger entry with the sources of each rule, author, tool, exposure of all three roles, the list of files that the writer had, reviewer, and hits of the search. A model may know Scout Suite from its training (L-07). The entry says so, and the search is the measure against it.
- **This planning session** has read inherited conditions, names and a few titles. It can specify and check. It does not write.
- **Own rules** are only listed with source and level. A missing source is looked up, and the rule stays as it is.

## Comparison before and after

Ticket 107 records the outcomes at `c1112d05d` with synthetic data: the test accounts, the rule cases, and data generated from the conditions of **both** versions, so that each condition is met, not met and undecidable. Both versions run in the same engine.

| Compared for each rule and set of arguments | Allowed difference |
|---|---|
| Rule ID, file name, number and order of arguments | None |
| Enabled and level, in every ruleset | Only an approved one |
| Checked items and the name of each item | None. Saved exceptions and comparisons of reports hang on them |
| Outcome of each item: insecure, secure, unknown | Listed with reason and source, approved by the owner. **Fewer insecure items, or unknown that becomes secure, stops the ticket** |
| Finding status, evidence policy, evidence fields, marked setting | None, or approved |
| Findings after a saved exceptions file is applied | The same items are excepted |
| Title, rationale, remediation, references | Expected to change; checked for escaping, links and the guide |
| Fields in JSON, SQLite, CSV, SARIF, OCSF and the Security Report file | The same fields. Only the texts differ |

A rule without data for both answers does not count as compared and is named. The tool must notice a deliberately changed level, item name, outcome and exception.

**Two steps for a repair.** First the replacement with equal outcomes, then the repair in its own commit with a test that fails before it. So a changed finding never hides behind new texts.

**Rollback.** Each batch is one commit; its revert brings back the old files, and the reversal gets an approved entry in `rollbacks` of the record. Results, exceptions and rulesets of users have no new format, so nothing needs a migration.
Reports that were written before keep their texts.

## Left by earlier phases

| Entry | Meaning for the rules | Proposal |
|---|---|---|
| Policy check of SNS, SQS and SES, not in the scope of [ticket 76](../pci-01r/issues/76-d20-public-statements-with-a-condition.md) | The rules for world-open policies still use a list of condition names from Scout Suite. It is weaker than the operator `allowsEveryone` of the S3 rules. Compared with 25 made-up conditions, it disagrees in **both** directions: false alarms, and possible false clean results at the level "danger". The owner gets the details in the session | Decision C |
| The same list in four IAM rules | `iam-assume-role-policy-allows-all` asks who may come in, so the operator fits. `iam-inline-policy-for-role`, `iam-managed-policy-for-role` and `iam-managed-policy-allows-full-privileges` judge policies without a principal, where the operator has no answer | Decision C |
| [X-13](../../docs/pci/PCI-02/DISAGREEMENTS.md) | Reading by everyone is "warning", reading by every AWS account is "danger" | Decision F |
| X-48 | Without a credential report, rules about the root user and unused credentials look not applicable instead of incomplete | Decision F |
| X-46, X-47, X-49 | Permissions page and credential page. No rule reads them | Not in this phase; they stay on the list |
| F-4 of the [review](../../docs/pci/PCI-03/LOCAL-MODULES.md#defects-found-while-reading) | Two places still cut evidence without a note: 50 observations of a load balancer, 64 gaps of a Region. The outcome is right | Own small ticket. It is collector code and not a rule |
| X-26 to X-30, X-38, X-39 | Faults of the engine that is gone | Nothing to do. Ticket 107 keeps cases for them |
| X-01, X-24, X-37 | Google Cloud, Kubernetes, Aliyun | Not in this phase |

## Decisions of the owner

| ID | Question | Accepted on 2026-12-29 |
|---|---|---|
| A | **Q-04:** what happens to the 36 inherited rules that are not enabled by default? [List](#the-36-rules-that-are-not-enabled) | Write 29 anew and retire 7. The default scan does not change |
| B | **Q-06:** which sources may be used, and how? [Terms](#terms-of-the-sources) | AWS documentation as source of facts, with a link and without its sentences. CIS by control number only, without benchmark text or a claim of compliance. Numbers of CIS 1.0.0 and 1.1.0 are dropped if they cannot be checked against the original; 1.2.0 and 7.1.0 stay. **Changed 2026-12-31 (E-91):** no old version is supported; only 7.1.0 stays |
| C | The weaker policy check: copy or repair? | Repair, after the replacement and in its own commit. SNS, SQS and SES in ticket 37 and the trust policies in ticket 33 use `allowsEveryone`. The three rules about policies without a principal get a requirement of their own in ticket 33, and the owner sees their changed findings first. **Accounts can have more findings of level "danger", and fewer false ones** |
| D | Where do the rule files live, and what counts as inherited? Paths, levels and brackets are given by the contract, so an independent rule shares lines with the old one, and even 253 lines of our own rules count. `piarun` allows 0 | Replace in place, and move the whole folder to `piarun/providers/aws/rules` once, in ticket 38; own files stay byte for byte the same. As in E-55, lines that only the rule format gives do not count in `piarun`. Texts and addresses count and must be 0. **Changed 2026-12-31 (E-89):** addresses of the AWS documentation are listed with a reason and do not count. A condition that equals the inherited one is listed, and the checker writes why it can hardly look different. The effect of the changed method is reported apart from replaced lines (E-35) |
| E | New titles are visible in reports, exports and the file for Piarun Security Report. Is that accepted? | Yes. The rule ID is the stable name. The titles of eight S3 rules are arguments in the rulesets and change there |
| F | Levels and open disagreements | Levels stay, with one change: `s3-bucket-AllUsers-read` becomes "danger" (X-13). X-48 is repaired in ticket 33. If ticket 32 finds other levels without a good reason, the owner gets a list and decides then |
| G | How strict is the separation, and how long does an old rule stay? | Three roles and the exported folder, as above. The old rule is deleted in the commit that replaces it, as in decision C of PCI-05; no second ruleset and no option. The owner reads the ten samples of ticket 32 before the other rules are written |

### The 36 rules that are not enabled

| Rules | Used today by | Recommendation |
|---|---|---|
| 14 `logs-no-alarm-*`; `iam-password-policy-no-lowercase-`, `-uppercase-`, `-number-` and `-symbol-required`; `iam-user-unused-access-key-initial-setup` | Rulesets `cis-1.2.0` and `detailed` | **Keep (19).** Without them the CIS profile loses 19 of its 47 files. Our own `cloudwatch-security-metric-alerting-missing` in the default ruleset says whether a Region has such alarms at all, and not for which of the 14 events. The 14 look at metric filters only and know one spelling of each; the requirement says so, and the title may not promise an alarm |
| `ec2-instance-type`, `ec2-instance-types`, `ec2-instance-with-public-ip`, `iam-assume-role-no-mfa`, `iam-inline-policy-` and `iam-managed-policy-allows-non-sts-action`, `vpc-subnet-with-default-acls` | `detailed` only | **Keep (7)** |
| `ec2-security-group-whitelists-unknown-cidrs`, `-unknown-aws`, `-non-elastic-ips` | No ruleset, but they are the only rules that use the option `--ip-ranges` | **Keep (3)**, not enabled |
| `rds-postgres-instance-with-invalid-certificate` | `detailed` only | **Retire.** It looks for instances created before August 2014. `rds-instance-ca-certificate-deprecated` judges today's certificates |
| `ec2-security-group-whitelists-aws-ip-from-banned-region` | No ruleset | **Retire.** The "banned" Regions are fixed to those outside of the US |
| `ec2-instance-in-security-group`, `iam-human-user-with-policies`, `iam-service-user-with-password`, `iam-user-not-in-category-group`, `iam-user-not-in-common-group` | No ruleset; each needs a list that a user writes into an own ruleset | **Retire (5)**, unless the owner knows somebody who uses them |

A retired rule in a user's own ruleset gives a message that it was not evaluated, and never a pass. Its saved exceptions have no effect any more. With this recommendation 140 rule files are written: 38 in ticket 33, 45 in 34, 23 in 35, 26 in 36 and 8 in 37.

### Terms of the sources

Read on 2026-12-29. This is a technical note and not legal advice; ticket 32 records version and date for each source.

| Source | Terms | What follows |
|---|---|---|
| [AWS documentation](https://aws.amazon.com/terms/) (`docs.aws.amazon.com`) | CC BY-SA 4.0, code in it MIT-0 | Copied text would bring attribution and share-alike into rule files under GPL-2.0-only. So facts, names and links only. This also holds for remediations |
| Other AWS pages, such as blogs | No copying without consent | Link only, and only if no documentation says the same |
| [CIS Benchmarks](https://www.cisecurity.org/terms-of-use-for-non-member-cis-products) | PDF under CC BY-NC-SA 4.0; no work directly based on it; no claim of a level of compliance | No text, titles or order of the benchmark. Control numbers as a [mapping](../../GLOSSARY.md), with the note that it proves no compliance. The terms do not mention mappings to numbers: **open**, for the lawyer with A-10 |
| [NIST publications](https://www.nist.gov/open/copyright-fair-use-and-licensing-statements-srd-data-software-and-technical-series-publications) | Reuse allowed with citation; parts by others can be protected | Usable as source |
| Blogs and research of others, 8 links in inherited rules | Not checked | Not used. The writer finds the primary source |

## Rules for this phase

- Offline, synthetic data, no scan of a real account, no new permission, no new request. Full CI for a ticket runs on a branch `ticket-NUMBER`, and each push needs the owner's word.
- A source must say what the rule claims. If none is found, the rule goes to the owner with a proposal; it is neither kept silently nor dropped silently.
- Words from the [glossary](../../GLOSSARY.md). A text claims no more than the condition proves: "candidate for review" stays that.
- Texts are untrusted for the report like every other value; the tests for escaping run for each batch.
- Rule files are data and have no size limit, but tools and tests keep the limits of the [architecture ratchet](../../docs/architecture-ratchet.md).
- Kubernetes (ticket 58) has its own worktrees and rules. Shared files, such as the check for copied text, are only added in this phase and not changed for others.

## Not in scope

New rules, services or coverage; rules of other providers; changes of collectors, except X-48; the look of the report (PCI-07); a change of the licence.

## Risks

| Risk | Measure |
|---|---|
| A detection gets lost and an account looks cleaner | Ticket 107 first; fewer insecure items stop the ticket; four cases for each rule |
| The new text is a paraphrase of the old one | Separate writers without the files, requirement as a table, search against all upstream rules |
| The tool knows Scout Suite from its training | Recorded as exposure that cannot be excluded; search and review |
| An inherited error is copied through the requirement | The source decides, and the inherited rule does not. A difference between both is a disagreement for the owner |
| Saved exceptions stop working | Item names and marked settings are compared, and an exceptions file is applied to both versions |
| The selection of rules is protected as a collection (L-11) | The list gives a requirement and a source for each rule; the evaluation is for PCI-12 |
| 140 rules are reviewed without care, because there are many | Batches of ten, samples for the owner, own parts not touched |
| Other systems look for titles | Announced in `MODERNIZATION_PROGRESS.md`; the ID is the key in every export |

## Acceptance of the phase

- [ ] All rule IDs of today are in the list with requirement, source and reason for the level. The only ones missing in the product are those that the owner retired.
- [ ] No title, rationale, remediation or reference comes from Scout Suite, and the search has no unexplained hit. Conditions equal to the inherited ones have a written reason.
- [ ] Own rule files are byte for byte the same after the move, or a ticket names the reason. Own parts of the 147 files are unchanged.
- [ ] The comparison covers every rule and set of arguments in both directions; every difference is approved. IDs, item names, evidence and exceptions are as recorded.
- [ ] Every rule that was written anew has insecure, secure, unknown and not-applicable cases where they apply, also those that are not enabled by default.
- [x] `default`, `detailed` and `filters` have the same enabled rules, levels and arguments, or approved differences. Profiles of saved reports are still recognised.
- [x] PCI-06 has 0 inherited lines by the method of decision D, and the effect of the method is stated apart.
- [ ] The read-only policy, the number of requests and the options are unchanged; the [budgets](../../docs/pci/PCI-02/BUDGETS.md) hold.
- [ ] Every batch has a ledger entry with the exposure of each role. Notices and licence texts are unchanged. A separate session has reviewed it.
- [ ] Full CI on the published commit, and the owner has seen the results before PCI-08 uses them.
