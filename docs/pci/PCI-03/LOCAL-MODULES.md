# PCI-03 Local modules that import nothing inherited

2026-12-25, [ticket 83](../../../.scratch/pci-01r/issues/83-review-local-modules.md), under the [programme charter](../../../.scratch/pci-programme/spec.md). Nothing is moved here.
The phases PCI-04 to PCI-08 take the modules of their row from this table.

## Result

| Result | Modules | Lines |
|---|---:|---:|
| Keep: moves without a change of the code | 4 | 76 |
| Keep after changes | 33 | 8,670 |
| Retire: package files with one sentence | 13 | 13 |

**Changed on 2026-12-26 (E-47):** three modules had the result "write anew". The owner decided that own code is not written a second time, so they are kept after changes too.

This code is worth keeping. The reason for changes is its form: 30 of the 37 modules with code are above a limit of the [ratchet](../../architecture-ratchet.md), and new code has no
allowance. Nearly all of them read and write the untyped tree of results, so they change when they get the [typed model](../../adr/0002-internal-model-and-external-formats.md).

## The five points of the independence standard

[Standard](../PCI-01/PCI-01-ROADMAP.md#independence-standard). No module fulfils all five today.

| Point | State |
|---|---|
| 1 Sources | Partly. The notes in `docs/modernization/` name AWS pages for many modules, but no module has a complete list. It is written when the module moves |
| 2 Not derived | No sign of derivation: the search of PCI-01 found no line from upstream and at most 2% similar lines for any module, and the reading found none. This proves nothing by itself |
| 3 Record | Missing for all. Each one needs a [ledger entry](../PROVENANCE-GOVERNANCE.md) with the source type `local-code`. The authors worked in this repository, so the exposure is `inherited-source` |
| 4 No dependency | True for direct imports. **Two modules reach inherited code through another local module:** `elbv2/waf_exposure.py` and `report_tools.py`. All depend on the inherited form of the results |
| 5 Behaviour | Partly. Column "Executed" shows how much the independent tests run, not whether they would notice a fault |

## Common parts to build first

Three things exist several times. They are written once, before the modules that use them move.

| Common part | Today | Best starting point |
|---|---|---|
| Networks: does a rule cover this port, and the whole internet? | Five versions: `cis_evidence`, `direct_https`, `p2_checks`, `p3b_correlation`, `waf_exposure`. Since ticket 87 all use `core/address_ranges.py` for split ranges (F-3) | `core/address_ranges.py`, `cis_evidence.py` |
| IAM policies: read statements, match actions and resources, order of Deny | Five versions: `policy_accuracy`, `relationship_graph`, `p3d_s3_grants`, `trust_review`, `public_policy`. One helper is there four times, word for word | `policy_accuracy.py` |
| Time: read a date in any form of the API | Two versions: `restore_assurance`, `coverage_reconciliation` | Either |

## Defects found while reading

Each one was confirmed with a synthetic call. None was repaired in the review itself. F-1 to F-3 are in the [list of disagreements](../PCI-02/DISAGREEMENTS.md).

| ID | Defect | List |
|---|---|---|
| F-1 | A resource policy that lets everyone in counts as restricted as soon as it has any Deny with a condition, for example the usual one for connections without TLS. The rule for open OpenSearch domains (level "danger") and the one for API Gateway miss it. **Repaired the same day** | X-19, [ticket 84](../../../.scratch/pci-01r/issues/84-d21-public-policy-with-a-conditional-deny.md) |
| F-2 | Broad reading rights for S3: `s3:GetBucketLocation` counts as broad reading, `s3:G*` does not. **Repaired the same day** | X-20, [ticket 86](../../../.scratch/pci-01r/issues/86-d23-broad-reads-of-s3.md) |
| F-3 | Two rules for `0.0.0.0/1` and `128.0.0.0/1` open a port to the whole internet, but four modules look for `0.0.0.0/0` only. **Repaired the same day** | X-21, [ticket 87](../../../.scratch/pci-01r/issues/87-d24-split-address-ranges.md) |
| F-4 | Evidence is cut without a note: 50 targets behind a load balancer, 64 gaps of a Region. `AGENTS.md` asks for an explicit note. The result itself stays right | PCI-05, PCI-06 |

## Modules

- **Above a limit**: values above a limit in the baseline of the ratchet. **Tests**: test files that name the module.
- **Executed**: share of the statements that `tests/contract/` and `tests/test_pci02a_*.py` run, measured at `7dcc01955` with Python 3.14. Loading a module alone gives up to about a third.

<!-- table -->
| Module | Lines | Above a limit | Tests | Executed | Result | Part of `piarun` | Phase | Reason |
|---|---:|---:|---:|---:|---|---|---|---|
| `ScoutSuite/core/finding_cards.py` | 477 | 16 | 4 | 53% | **keep after changes** | engine | PCI-06 | Works with both engines. One table in the core knows the fields of 21 evidence policies and imports the EC2 check: split by service when it moves with the evidence |
| `ScoutSuite/core/finding_confidence.py` | 160 | 3 | 4 | 92% | **keep after changes** | engine | PCI-04 | Pure and well tested. The lists of policy names become a property of each rule; the long function is split by kind of claim |
| `ScoutSuite/core/policy_profiles.py` | 56 | 2 | 0 | 24% | **keep after changes** | rules | PCI-06 | Pure. The table of rule names becomes data of the rules. No test calls it directly |
| `ScoutSuite/core/rule_evidence.py` | 1797 | 7 | 59 | 47% | **keep after changes** | rules, engine | PCI-06, PCI-04 | About 120 small, pure classifiers move with the rules of their service. The function that walks through the resources and counts is written with the engine, on the typed model |
| `ScoutSuite/core/run_context.py` | 436 | 2 | 67 | 73% | **keep after changes** | scan, providers | PCI-05 | Four tasks in one class: life cycle, record of gaps, count of calls, clients. Split by task; parts get it passed in instead of reading a global variable. `CollectionStatus` is used by tests only and goes |
| `ScoutSuite/output/safe_sqlite.py` | 59 | 2 | 4 | 76% | **keep after changes** | contracts, legacy | PCI-07 | Ticket 82 has a reader for schema 1 in `piarun`. This one reads older reports and moves for them, with its limits (size, depth, count, no code) |
| `ScoutSuite/providers/aws/coverage_matrix.py` | 263 | 7 | 3 | 91% | **keep after changes** | scan | PCI-05 | Good separation of "observed" and "assessed". Takes typed gaps instead of field names that end with `_status`; F-4 |
| `ScoutSuite/providers/aws/policy_actions.py` | 17 | 0 | 2 | 100% | **keep** | providers | PCI-05 | Reads one data file. Small, pure, tested |
| `ScoutSuite/providers/aws/resources/backup/restore_assurance.py` | 81 | 3 | 1 | 7% | **keep after changes** | rules | PCI-06 | Pure, takes answers of the API. One function above the limits; shares the reading of times with `coverage_reconciliation.py` |
| `ScoutSuite/providers/aws/resources/cis_evidence.py` | 262 | 12 | 1 | 66% | **keep after changes** | rules | PCI-06 | Four subjects in one file (network, flow logs, object logging, identity): split. Its network part is the best of five and becomes the common one |
| `ScoutSuite/providers/aws/resources/cloudwatch/security_alerting.py` | 90 | 2 | 0 | 9% | **keep after changes** | rules | PCI-06 | Pure. One function above the limits. No test calls it directly |
| `ScoutSuite/providers/aws/resources/coverage_reconciliation.py` | 436 | 18 | 5 | 32% | **keep after changes** | rules | PCI-06 | Four services in one file, and a circular import with the next module. Split by service |
| `ScoutSuite/providers/aws/resources/coverage_reconciliation_deep.py` | 529 | 20 | 2 | 33% | **keep after changes** | rules | PCI-06 | Changes results that the previous module wrote. Both become one step for each service that writes once |
| `ScoutSuite/providers/aws/resources/ec2/direct_https.py` | 112 | 4 | 4 | 15% | **keep after changes** | rules | PCI-06 | Pure. Uses the common network part; F-3 |
| `ScoutSuite/providers/aws/resources/ec2/p2_checks.py` | 115 | 5 | 1 | 65% | **keep after changes** | rules | PCI-06 | Pure. Three subjects; uses the common network part; F-3 |
| `ScoutSuite/providers/aws/resources/ec2/p4a_monitoring.py` | 13 | 0 | 1 | 75% | **keep** | rules | PCI-06 | Pure, takes the answer of the API, within all limits |
| `ScoutSuite/providers/aws/resources/eks_public/access_review.py` | 32 | 0 | 1 | 14% | **keep** | rules | PCI-06 | Pure, within all limits, exact check of the ARN |
| `ScoutSuite/providers/aws/resources/elbv2/p3b_correlation.py` | 282 | 14 | 2 | 18% | **keep after changes** | rules | PCI-06 | Two subjects (way around the WAF, names in certificates): split. Uses the common network part; F-3, F-4 |
| `ScoutSuite/providers/aws/resources/elbv2/p3d_health.py` | 89 | 4 | 2 | 47% | **keep after changes** | rules | PCI-06 | Pure. One function with the highest nesting for its size: split by target |
| `ScoutSuite/providers/aws/resources/elbv2/waf_exposure.py` | 138 | 4 | 1 | 19% | **keep after changes** | rules | PCI-06 | Reaches inherited code through `cdn_ranges.py`. The ranges are passed in. Uses the common network part; F-3 |
| `ScoutSuite/providers/aws/resources/iam/attack_paths_p5d.py` | 939 | 28 | 9 | 35% | **keep after changes** | rules | PCI-06 | Valuable and tested most. 939 lines with three subjects (workloads, EKS, resource policies); uses private functions of three modules. Split after the common IAM part exists |
| `ScoutSuite/providers/aws/resources/iam/collection_completeness.py` | 94 | 0 | 1 | 98% | **keep after changes** | providers | PCI-05 | Within all limits. Reads the count of calls from the global run context; it is passed in |
| `ScoutSuite/providers/aws/resources/iam/data_paths_p6d.py` | 139 | 4 | 1 | 80% | **keep after changes** | rules | PCI-06 | Clear structure. Uses private functions of three modules; follows `attack_paths_p5d.py` |
| `ScoutSuite/providers/aws/resources/iam/p3d_s3_grants.py` | 150 | 5 | 1 | 40% | **keep after changes** | rules | PCI-06 | Its comparison of action names was wrong and is repaired; F-2. `policy_accuracy.py` answers the same question: use that one, and keep the rest |
| `ScoutSuite/providers/aws/resources/iam/policy_accuracy.py` | 219 | 5 | 1 | 46% | **keep after changes** | rules | PCI-06 | The basis of the common IAM part: statements, "Not" elements, order of Deny. Split into reading, matching and scenarios |
| `ScoutSuite/providers/aws/resources/iam/relationship_graph.py` | 431 | 11 | 6 | 49% | **keep after changes** | rules | PCI-06 | Has a second, weaker matcher beside `policy_accuracy.py`. One matcher; the graph separate from the trust review |
| `ScoutSuite/providers/aws/resources/iam/relationship_graph_b2.py` | 323 | 12 | 2 | 58% | **keep after changes** | rules | PCI-06 | Extends the graph of the previous module in place. Both become one |
| `ScoutSuite/providers/aws/resources/iam/trust_review.py` | 113 | 4 | 2 | 36% | **keep after changes** | rules | PCI-06 | Pure. Two functions above the limits; uses the common IAM part |
| `ScoutSuite/providers/aws/resources/inspector2/reconciliation.py` | 116 | 3 | 1 | 6% | **keep after changes** | rules | PCI-06 | Repeats a comparison that `coverage_reconciliation.py` makes with more care. Merge; the comparison of the accounts stays |
| `ScoutSuite/providers/aws/resources/organization_cloudtrail_coverage.py` | 263 | 6 | 1 | 7% | **keep after changes** | rules | PCI-06 | Careful about missing data. One long function; gaps are returned instead of written to the global run context |
| `ScoutSuite/providers/aws/resources/public_policy.py` | 36 | 0 | 0 | 18% | **keep after changes** | rules | PCI-06 | Within all limits. Its answer was wrong for a common policy (F-1, repaired since). Becomes part of the common IAM part |
| `ScoutSuite/providers/aws/resources/rds/p3d_monitoring.py` | 176 | 6 | 1 | 26% | **keep after changes** | rules | PCI-06 | Pure. Alarms and subscriptions are two subjects: split |
| `ScoutSuite/providers/aws/resources/rds/p4a_controls.py` | 37 | 1 | 1 | 81% | **keep after changes** | rules | PCI-06 | Pure, takes the answer of the API. One function above one limit |
| `ScoutSuite/providers/aws/resources/rds/proxy_health.py` | 49 | 2 | 2 | 6% | **keep after changes** | rules | PCI-06 | Pure. One function above two limits; its third parameter is never used |
| `ScoutSuite/providers/aws/resources/s3/exposure.py` | 107 | 2 | 2 | 87% | **keep after changes** | rules | PCI-06 | Pure apart from the global run context. Right order of block settings, ownership, policy and ACL |
| `ScoutSuite/providers/aws/resources/vpc/p4a_default_vpc.py` | 14 | 0 | 1 | 23% | **keep** | rules | PCI-06 | Pure, within all limits |
| `ScoutSuite/report_tools.py` | 96 | 0 | 2 | 0% | **keep after changes** | report | PCI-08 | A command, within all limits. Works through `findings_report.py`, which reaches 144 inherited modules: moves when results are read by `piarun.contracts` |
| `ScoutSuite/providers/aws/resources/accessanalyzer/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/backup/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/bedrock/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/ecr_public/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/ecs_public/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/eks_public/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/guardduty/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/identitycenter/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/inspector2/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/macie/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/organizations/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/securityhub/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
| `ScoutSuite/providers/aws/resources/wafv2/__init__.py` | 1 | 0 | - | - | **retire** | - | PCI-11 | Only a sentence that describes the folder |
<!-- end of table -->

## Limits

- One reviewer, an AI session that has read inherited code. That is allowed for reviews; nobody else has checked it.
- The modules were read in full, except `rule_evidence.py`: of its classifiers only the outline was read, its shared parts in full.
- AWS facts in the modules, such as names of policies and states, were not compared with today's documentation. That belongs to the list of sources when a module moves.
- The search for defects was not systematic. Four were found by reading; there can be more.
- Local code that imports inherited code is not in this list. It is looked at in the phase that replaces what it imports.
