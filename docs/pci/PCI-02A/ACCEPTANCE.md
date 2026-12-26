# PCI-02A Acceptance: assessment correctness and data integrity

2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md) and the [approvals](../PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed) A-03 to A-06.
Base commit `86def4779`. **Result: accepted by the reviewing session; the owner's review is open.** The person who wrote the code also reviewed it.

## Repairs

Every repair has a regression test in `tests/test_pci02a_*.py`. Each test ran on the former code as well; "failed before" gives the result there.

| ID | Defect | Now | Failed before | Ticket |
|---|---|---|---|---|
| D-01, D-06 | A collector that failed while it was created was lost; order of lists depended on timing | A gap of its service; order of the input | 5 of 9 | [12](../../../.scratch/pci-01r/issues/12-d01-lost-child-failure.md), [15](../../../.scratch/pci-01r/issues/15-d06-stable-order.md) |
| D-02 | A missing value counted as "not flagged" | The item is undetermined, rule and service are incomplete | 2 of 4 probes | [16](../../../.scratch/pci-01r/issues/16-d02-missing-values.md) |
| D-03, D-08 | A failed write destroyed the results; encoding of the operating system | A file is replaced completely or not at all, exit code 109; UTF-8 | 18 of 23 | [14](../../../.scratch/pci-01r/issues/14-d03-atomic-results.md), [19](../../../.scratch/pci-01r/issues/19-d07-d08-confirm-or-close.md) |
| D-04, D-10 | `--update` dropped gaps; a logged error left none | Gaps, coverage and time of collection are taken over | 8 of 12 | [13](../../../.scratch/pci-01r/issues/13-d04-update-keeps-gaps.md), [63](../../../.scratch/pci-01r/issues/63-d10-logged-errors-leave-a-gap.md) |
| D-05 | Items of lists were followed by position | Additional key from the content in results, exceptions, exports and comparison | Checked in Chrome too | [17](../../../.scratch/pci-01r/issues/17-d05-item-identity.md) |
| D-09 | A frozen provider kept diagnostic values | Names and kinds only | 2 of 8 | [18](../../../.scratch/pci-01r/issues/18-d09-deferred-provider-values.md) |

Found by the new tests of PCI-02 and repaired under A-05:

| ID | Defect | Failed before | Ticket |
|---|---|---|---|
| D-11 | Whether the inline policies of a role were read got lost | 1 of 2 | [64](../../../.scratch/pci-01r/issues/64-d11-role-policy-status-is-lost.md) |
| D-12 | One refused list of subnets cost the whole report | 1 of 2 | [65](../../../.scratch/pci-01r/issues/65-d12-unlisted-subnet-loses-the-report.md) |
| D-13 | Refused details looked like empty ones: false alarms, or no report | 6 of 6 | [66](../../../.scratch/pci-01r/issues/66-d13-refused-details-look-empty.md) |
| D-14 | A report that `--local` evaluated again lost its gaps and became clean | 3 of 4, with D-15 | [67](../../../.scratch/pci-01r/issues/67-d14-replay-loses-gaps.md) |
| D-15 | An SQLite report could not be evaluated again on Windows; caused by the repair of D-03 | with D-14 | [68](../../../.scratch/pci-01r/issues/68-d15-sqlite-replay-on-windows.md) |
| D-16 | Known network ranges were read again for each grant; the repair of D-02 nearly doubled that | 1 of 13 | [69](../../../.scratch/pci-01r/issues/69-d16-network-ranges-read-again.md) |
| D-17 | A report with more than about 3,400 resources did not open | Seen in Chromium | [70](../../../.scratch/pci-01r/issues/70-d17-large-report-does-not-open.md) |

Repaired by the owner's decision after the first acceptance, all at the level "danger":

| ID | Defect | Failed before | Ticket |
|---|---|---|---|
| D-18 (X-08) | Secrets such as `DB_PASSWORD=...` were not found | 8 of 23 and the contract case | [74](../../../.scratch/pci-01r/issues/74-d18-secrets-with-a-prefix.md) |
| D-19 (X-10) | Old TLS policies of Classic Load Balancers were not found: names used twice, a second Region, predefined policies | 8 of 8 and the contract case | [75](../../../.scratch/pci-01r/issues/75-d19-classic-load-balancer-policies.md) |
| D-20 (X-12) | Public bucket policies with a condition were skipped | 2 contract cases | [76](../../../.scratch/pci-01r/issues/76-d20-public-statements-with-a-condition.md) |
| D-21 (X-19) | OpenSearch domains and APIs that are open to everyone counted as restricted when a Deny had any condition | 27 of 38 | [84](../../../.scratch/pci-01r/issues/84-d21-public-policy-with-a-conditional-deny.md) |
| D-22 (X-22) | The same for an Allow with any condition | 10 of 49 | [85](../../../.scratch/pci-01r/issues/85-d22-public-policy-with-a-condition.md) |
| D-23 (X-20) | Broad reading rights for S3 were compared as text | 17 of 50 | [86](../../../.scratch/pci-01r/issues/86-d23-broad-reads-of-s3.md) |
| D-24 (X-21) | Split address ranges did not count as the whole internet | 25 of 54 | [87](../../../.scratch/pci-01r/issues/87-d24-split-address-ranges.md) |
| D-25 (X-23) | The same in the inherited rules for open ports, RDS and Redshift; the Redshift rule did not know `::/0` | 75 of 178 | [88](../../../.scratch/pci-01r/issues/88-d25-split-ranges-in-inherited-rules.md) |
| D-26 (X-31, X-32) | Managed policies with one statement as an object, or with a resource as a text | 2 | [102](../../../.scratch/pci-01r/issues/102-d26-other-forms-of-a-policy.md) |
| D-27 (X-34) | Google Cloud cannot list the projects at the moment | 1 | [103](../../../.scratch/pci-01r/issues/103-d27-no-projects-is-a-gap.md) |

D-07 is closed without a change. **D-15 and half of D-16 were mistakes of this phase**, found by its own tests before the first push.

## Acceptance criteria

| Criterion | Evidence |
|---|---|
| Each defect has a test that failed before | Tables above |
| No other result changes | Comparison of 434 verdicts before and after D-02: 6 changed, all from "passed" to "incomplete". Golden and characterization files are unchanged |
| Schema 1 stays readable, schema 0 too | [`test_history.py`](../../../tests/contract/test_history.py), both formats |
| Exit code 109 conflicts with nothing | [External contracts](../EXTERNAL-CONTRACTS.md); 109 already meant a failed HTML report and now covers every file of the report. All other codes keep their meaning |
| Frozen providers | Three files of Google Cloud functions, D-09 only. No file of Azure, Kubernetes or another provider changed |

## What users notice

- "Incomplete" in places that said "passed", above all for Azure and Google Cloud, whose rules have no evidence policy.
- A saved report without a status is incomplete when it is evaluated again or used with `--update`.
- Exit code 109 instead of 200 when results cannot be written.
- More findings of level "danger" for S3, Classic Load Balancers and secrets in configuration.
- Additional fields: `load_balancers` and `reference_policy_name` of a Classic Load Balancer policy, `item_keys`, `undetermined_items`, `services_from_earlier_run`, `instance_profiles_inventory_status`, `inline_policy_collection_status`; `resource_key` in
  exports and the fingerprint `scoutsuiteFinding/v2` beside v1.

## Residual risks

- Exceptions without a key still name a position. The report warns, but the user must renew them.
- Known disagreements between documentation and rules are repaired for three only, 15 are open: [list](../PCI-02/DISAGREEMENTS.md).
- Repairs in inherited files are maintenance. They do not count towards independence.

Checks and limits of the ratchet: [PCI-02 acceptance](../PCI-02/ACCEPTANCE.md#checks). Rollback: revert the commits of a ticket; D-13 to D-17 depend on D-02 to D-04, D-18 to D-20 on nothing.
