# Differences between both engines

[Ticket 95](../../../.scratch/pci-01r/issues/95-compare-both-engines.md). Both engines judged the same synthetic data, and a gate compared every item.
**The inherited engine is gone since [ticket 100](../../../.scratch/pci-01r/issues/100-remove-the-old-evaluation.md), and the gate with it.** "Today" on this page means 2026-12-26 before that. Commit `4103175ce` is the last one with both engines, the gate and the list.
The exact list (rule, case, item, both outcomes) is [engine-differences.json](https://github.com/romanoff5/piarun-cloud-security/blob/4103175ce/tests/data/engine-differences.json). This page gives each reason once, with its source, a recommendation and the decision of the owner.
The owner decided on 2026-12-26 (E-44 to E-46): eleven reasons are approved, and six are repaired. **No difference is open.** The tool, the list and this page were made by one session; it decided nothing.

## Numbers

| Provider | Rule files | With arguments | Decided alike as secure and insecure | Conditions | Not both met and not met | Cases | Differences |
|---|---|---|---|---|---|---|---|
| Aliyun | 18 | 18 | 15 | 14 | 1 | 206 | 40 |
| AWS | 340 | 392 | 391 | 620 | 8 | 7,443 | 978 |
| Azure | 81 | 87 | 87 | 114 | 0 | 1,449 | 95 |
| DigitalOcean | 29 | 29 | 29 | 31 | 0 | 343 | 29 |
| Google Cloud | 119 | 125 | 124 | 163 | 0 | 2,085 | 151 |
| Kubernetes | 174 | 179 | 146 | 381 | 3 | 3,861 | 428 |
| OCI | 10 | 10 | 10 | 8 | 0 | 117 | 20 |
| **All** | **771** | **840** | **802** | **1,331** | **12** | **15,504** | **1,741** |

Two of the 771 files came with the repair of DIFF-08. Before the repairs there were 769 files and 1,782 differences.

All 21 rulesets of the product are compared too. A rule without data is no match: a rule counts only if both engines called the same item secure, and the same item insecure.

| Kind, by risk | Differences | Reasons |
|---|---|---|
| Insecure becomes secure | 221 | DIFF-05, DIFF-06. All are false alarms of today's engine |
| Insecure becomes unknown | 20 | DIFF-03, DIFF-04, DIFF-06 |
| Unknown becomes secure | 10 | DIFF-07 |
| Newly insecure | 42 | DIFF-09, DIFF-10 |
| Newly unknown or incomplete | 1,442 | DIFF-04, DIFF-14 to DIFF-17 |
| Other: an error becomes secure | 6 | DIFF-10 |

## Reasons, by risk

"Today" is the inherited engine, "new" is `piarun`. A difference that becomes unknown makes the finding incomplete, so it never looks clean.

| ID | Rules (differences) | Today | New | Reason and source | Recommendation | Decision |
|---|---|---|---|---|---|---|
| DIFF-03 | AWS `iam-ec2-role-without-instances` (1) | Insecure, although a part of the service could not be read | Unknown | The value that is missing can be in the part that could not be read ([meaning of a gap](../../../GLOSSARY.md)) | Approve. Only if access is missing | Approved by the owner on 2026-12-26 |
| DIFF-04 | AWS `ec2-security-group-opens-all-ports`, `-port-range`, `-plaintext-port-FTP`, `-Telnet` (14) | The name of a port is judged although the port itself is `null` | Unknown | No value is unknown ([rules for all operators](../RULE-FORMAT.md#rules-for-all-operators)). No collector writes `null` there | Approve | Approved by the owner on 2026-12-26 |
| DIFF-05 | 29 Kubernetes rules about containers: privileges, capabilities, file system, hardening (215) | Every container is insecure, whatever it is set to | The container is judged: safe settings are secure | The condition asks for the container, and today's engine looks at its name; X-36. Fewer insecure items, all false alarms | Approve | Approved by the owner on 2026-12-26 |
| DIFF-06 | Kubernetes `rbac-dangerous-grants`, `rbac-dodgy-subjects`, `rbac-permissive-bindings` (18) | Always insecure | Judged; secure or unknown | Today's engine does not know `not`; X-24. Fewer insecure items, all false alarms | Approve | Approved by the owner on 2026-12-26 |
| DIFF-07 | Kubernetes `daemonset-container-running-as-root-user`, `-group` (10) | A container that is `null` is unknown | Secure | `notNull` always gives an answer ([values](../RULE-FORMAT.md#values)). Only `null` as a whole container does this; Kubernetes refuses that | Approve | Approved by the owner on 2026-12-26 |
| DIFF-09 | Google Cloud `cloudsql-instance-with-no-backups` (6) | Never insecure | Insecure if there is no backup | As DIFF-05, in the other direction; X-36. **A false clean result today** | Approve | Approved by the owner on 2026-12-26 |
| DIFF-10 | Six AWS rules about network ACLs and subnets (42) | One item with a missing value ends the rule: it forgets every other item and looks as if there was nothing | Every item is judged | An error in one item ends neither the rule nor another ([evaluation](../RULE-FORMAT.md)); X-39. **A false clean result today** | Approve | Approved by the owner on 2026-12-26 |
| DIFF-14 | All 840 rules (984) | "Not applicable" if the path of the rule was not collected | Incomplete | A path that does not exist is a gap ([evaluation](../RULE-FORMAT.md)); X-30 | Approve | Approved by the owner on 2026-12-26 |
| DIFF-15 | 46 AWS rules with an evidence policy (109) | "Passed" or "not applicable", although an item is unknown | Incomplete | Both engines call the item unknown; today a later step hides it; X-38 | Approve | Approved by the owner on 2026-12-26 |
| DIFF-16 | 14 rules with `empty` (54) | A missing value is secure | Unknown | For `empty`, no value is unknown; X-27 | Approve | Approved by the owner on 2026-12-26 |
| DIFF-17 | 26 AWS rules about policies and address ranges (288) | A statement or range without what the rule asks for is secure | Unknown | A value of the wrong type or no value is unknown; X-29 | Approve | Approved by the owner on 2026-12-26 |

Threat: DIFF-09 and DIFF-10 hide missing backups and open network ACLs today; the new engine shows them.

## Repaired rule files

Rule files serve both engines, so these repairs also change scans **without** `--engine piarun`. `tests/test_repaired_rule_files.py` and `tests/test_repaired_dns_ruleset.py` have the cases for both engines. The effect was compared with the results of today's engine before the repair.

| Reason | Repair | What changes for scans of today |
|---|---|---|
| DIFF-01, five Google Cloud rules `computeengine-firewall-rule-*` | The path ends at each port and not at the list of ports | Findings, items and exceptions are the same. The field `path` of these findings in the report ends with `allowed_traffic.id.id` |
| DIFF-02, Kubernetes `networkpolicy-unrestricted-cluster-network-ingress` | One condition looks for a rule for incoming traffic without any limit | **Fewer findings.** A policy that limits ports or pods is no longer reported. Policies with an unlimited rule are reported as before, under the same names. An exception for a policy that is no longer reported has no effect |
| DIFF-08, AWS ruleset `detailed.json` | Two entries with two rule files, `ec2-security-group-opens-known-port-to-all-in-use.json` and `-not-used.json`, instead of `versions` | The same two rule IDs, levels, items and exceptions, compared for 28 sets of data. **New titles and texts:** they now say whether the security group is in use; before, both findings had the same title. Own rulesets with `versions` work as before in today's engine |
| DIFF-11, AWS `iam-unused-credentials-not-disabled` | The password state `not_supported` of `<root_account>` is no gap | Findings are the same. Old access keys of the root user are still reported |
| DIFF-12, Google Cloud ruleset `cis-1.1.0` | `.json` added to two names | **More findings**, only with this optional ruleset: `dns-zones-key-signing-key-using-rsasha1` and `dns-zones-zone-signing-key-using-rsasha1` are evaluated now. Both rule files always existed and are part of the default ruleset. As there, a zone without DNSSEC has no algorithm, so these two findings are incomplete and never clean |
| DIFF-13, Azure ruleset `cis-1.2.0` | Nine names moved into `rules`; all their files exist | **More findings**, only with this optional ruleset: seven rule files with eight entries are evaluated now. Two entries stay switched off |

## Not decided in both directions

38 of the 840 do not count as decided alike. For 33 of them a difference above is the reason: both outcomes occur, and the engines disagree. No data can decide the other five. The first four are faults of the rule files that are the same in both engines. They were not part of the decision and are **open**:

| Rule | Why |
|---|---|
| Aliyun `ram-user-unused-api-key`, `ram-user-unused-console-password`, `ram-user-with-old-api-key` | The path ends at the list of keys and not at a key, so both engines say unknown (X-37) |
| Kubernetes `daemonset-container-allowing-privilege-escalation` | A wrong name in the path: always insecure in both engines (X-37) |
| AWS `ec2-security-group-whitelists-non-elastic-ips` | Needs the address ranges of the user, which are empty here |

12 of 1,331 conditions were not both met and not met. Kubernetes: two of the rule with the wrong name, one of `networkpolicy-unrestricted-cluster-network-egress`. Aliyun: one of the keys.
AWS: `notNull`, `notEmpty` or `withKey` on an object that is always there when the rule asks (4), lists of addresses that are empty without the file of the user (3), and the list of AWS addresses in the US (1).

Found beside this and not changed: `networkpolicy-unrestricted-cluster-network-ingress` also asks for `policy_types`, but Kubernetes writes `policyTypes`. So its part about policies without incoming traffic never applies, in both engines.

## Faults of the new side

Two clear faults against [RULE-FORMAT.md](../RULE-FORMAT.md) were repaired before the owner's decisions.

- A principal that is no text and no list (`{"AWS": null}`, a number) was "not public" and so secure. It is unknown now.
- A Region with a name that no Region can have ended the whole scan with exit code 106. Now the gap is recorded without the name.

**Found when the inherited engine was removed**, because its own tests then asked the new one. The comparison had not seen them:

- `0.0.0.0/0` together with both of its halves gave three items instead of one. A range inside of another one opens nothing more, so only `0.0.0.0/0` is reported ([ticket 88](../../../.scratch/pci-01r/issues/88-d25-split-ranges-in-inherited-rules.md)). Now both answers are equal for 7,018 cases: every choice of one to six out of eleven ranges.
- A gap without a reason code or scope in the report of an older version ended the evaluation with exit code 106. Now it is a gap with the reason `UnclassifiedError`.

If the evidence of a rule cannot be read, the finding is incomplete with both engines. The new one also keeps the items that the rule flagged; the inherited one dropped them.

## Points that were known before

| Point | Result |
|---|---|
| Root user in `iam-unused-credentials-not-disabled` | Repaired, DIFF-11 |
| Five firewall rules of Google Cloud | Confirmed with the form of the collector, and repaired, DIFF-01 |
| Kubernetes: `daemonset-container-allowing-privilege-escalation`, three `rbac-*` | The first is the same in both engines (X-37); the others are DIFF-06 |
| Aliyun `ram-user-*`, `networkpolicy-unrestricted-cluster-network-ingress` | The first are the same in both engines (X-37); the other is repaired, DIFF-02 |
| A gap of `ec2` reaches `vpc` | Works: with that gap, 13 findings of `vpc` are incomplete |
| `versions` in `detailed.json` | Repaired, DIFF-08 |
| Missing files of `cis-1.1.0` | Repaired, DIFF-12. The files were never missing; their names in the ruleset were wrong |
| A Google Cloud scan with the new engine once stopped without a visible error | **Did not happen again, cause unknown.** 600 scans (200 each of Google Cloud, Azure and AWS messaging) with the new engine and the real libraries [ended normally on GitHub](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51915424873), and about 300 before that on the computer of the developer. `tests/rule_data/repeated_scans.py` repeats it |

## How it works

- **Data:** for each condition, data in which this condition alone decides; the same with a missing value, with `null`, in turned order and as a list; nothing collected; no access; access to a part. Besides that, synthetic accounts
  from the real collectors (AWS, Azure storage, Google Cloud storage), and by hand the forms that the collectors of Google Cloud, Aliyun and Kubernetes write.
- **Limits:** the data follows the rule files. If a collector writes another form, only the accounts and the cases by hand show it, as for DIFF-01. For DIFF-02 a case by hand first had a form that Kubernetes does not write; it is corrected. The data is checked with the new engine, so a fault there can leave out a case;
  the numbers in the gate then go down, and it fails.
- **Gate:** it fails if a difference appears, changes or disappears, if a number changes, or if a reason has no decision here. It went with the inherited engine. Its data stays in `tests/rule_data/`: `tests/data/evidence.json` and the tests of repaired rule files use it.
- **A decision** is written into the last column: `Approved by the owner on YYYY-MM-DD`. After a repair the differences disappear, and their lines have to leave the list.
