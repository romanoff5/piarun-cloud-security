# Differences between both engines

[Ticket 95](../../../.scratch/pci-01r/issues/95-compare-both-engines.md). Both engines judge the same synthetic data, and `tests/test_engine_comparison.py` compares every item.
The exact list (rule, case, item, both outcomes) is [engine-differences.json](../../../tests/data/engine-differences.json). This page gives each reason once, with its source, a recommendation and the decision of the owner.
**No difference is approved yet.** The tool, the list and this page were made by one session; it did not decide anything.

## Numbers

| Provider | Rule files | With arguments | Decided alike as secure and insecure | Conditions | Not both met and not met | Cases | Differences |
|---|---|---|---|---|---|---|---|
| Aliyun | 18 | 18 | 15 | 14 | 1 | 206 | 40 |
| AWS | 338 | 390 | 389 | 618 | 8 | 7,333 | 981 |
| Azure | 81 | 87 | 87 | 114 | 0 | 1,449 | 103 |
| DigitalOcean | 29 | 29 | 29 | 31 | 0 | 343 | 29 |
| Google Cloud | 119 | 125 | 119 | 163 | 6 | 2,085 | 179 |
| Kubernetes | 174 | 179 | 146 | 382 | 5 | 3,860 | 430 |
| OCI | 10 | 10 | 10 | 8 | 0 | 117 | 20 |
| **All** | **769** | **838** | **795** | **1,330** | **20** | **15,393** | **1,782** |

All 21 rulesets of the product are compared too. A rule without data is no match: a rule counts only if both engines called the same item secure, and the same item insecure.

| Kind, by risk | Differences | Reasons |
|---|---|---|
| Insecure becomes secure | 221 | DIFF-05, DIFF-06. All are false alarms of today's engine |
| Insecure becomes unknown | 28 | DIFF-01, DIFF-02, DIFF-03, DIFF-04, DIFF-06 |
| Unknown becomes secure | 10 | DIFF-07 |
| Newly insecure | 42 | DIFF-09, DIFF-10 |
| Newly unknown or incomplete | 1,462 | DIFF-01, DIFF-04, DIFF-11, DIFF-14 to DIFF-17 |
| Other: rulesets, or an error becomes secure | 19 | DIFF-08, DIFF-10, DIFF-12, DIFF-13 |

## Reasons, by risk

"Today" is the inherited engine, "new" is `--engine piarun`. A difference that becomes unknown makes the finding incomplete, so it never looks clean.

| ID | Rules (differences) | Today | New | Reason and source | Recommendation | Decision |
|---|---|---|---|---|---|---|
| DIFF-01 | Five Google Cloud rules `computeengine-firewall-rule-*` (26) | Ports in the form of the real collector, a list, are judged one by one: an open port is insecure | The open port is not named, the finding is incomplete | **Real findings get lost.** The path of the rules ends at the list and not at its elements ([paths](../RULE-FORMAT.md#paths)); X-37 | Repair the five rule files before ticket 99. Google Cloud is frozen, so this needs a permission | Open |
| DIFF-02 | Kubernetes `networkpolicy-unrestricted-cluster-network-ingress` (2) | Every policy with ingress rules is insecure, also one that is limited to ports | Unknown | `id` in the condition means several objects, and nobody can say which; X-37 | Repair the rule file. A correct rule finds the open policy and not the limited one | Open |
| DIFF-03 | AWS `iam-ec2-role-without-instances` (1) | Insecure, although a part of the service could not be read | Unknown | The value that is missing can be in the part that could not be read ([meaning of a gap](../../../GLOSSARY.md)) | Approve. Only if access is missing | Open |
| DIFF-04 | AWS `ec2-security-group-opens-all-ports`, `-port-range`, `-plaintext-port-FTP`, `-Telnet` (14) | The name of a port is judged although the port itself is `null` | Unknown | No value is unknown ([rules for all operators](../RULE-FORMAT.md#rules-for-all-operators)). No collector writes `null` there | Approve | Open |
| DIFF-05 | 29 Kubernetes rules about containers: privileges, capabilities, file system, hardening (215) | Every container is insecure, whatever it is set to | The container is judged: safe settings are secure | The condition asks for the container, and today's engine looks at its name; X-36. Fewer insecure items, all false alarms | Approve | Open |
| DIFF-06 | Kubernetes `rbac-dangerous-grants`, `rbac-dodgy-subjects`, `rbac-permissive-bindings` (18) | Always insecure | Judged; secure or unknown | Today's engine does not know `not`; X-24. Fewer insecure items, all false alarms | Approve | Open |
| DIFF-07 | Kubernetes `daemonset-container-running-as-root-user`, `-group` (10) | A container that is `null` is unknown | Secure | `notNull` always gives an answer ([values](../RULE-FORMAT.md#values)). Only `null` as a whole container does this; Kubernetes refuses that | Approve | Open |
| DIFF-08 | AWS ruleset `detailed.json`, `ec2-security-group-opens-SSH-port-to-all` (3) | Two rule IDs: `-in_use` with level danger, `-not_used` with warning | One ID with level danger | `versions` are notes without influence ([rulesets](../RULE-FORMAT.md)); X-35. The groups are the same. Exceptions for the old IDs stop working | Owner's choice: approve, or write two entries into the ruleset | Open |
| DIFF-09 | Google Cloud `cloudsql-instance-with-no-backups` (6) | Never insecure | Insecure if there is no backup | As DIFF-05, in the other direction; X-36. **A false clean result today** | Approve | Open |
| DIFF-10 | Six AWS rules about network ACLs and subnets (42) | One item with a missing value ends the rule: it forgets every other item and looks as if there was nothing | Every item is judged | An error in one item ends neither the rule nor another ([evaluation](../RULE-FORMAT.md)); X-39. **A false clean result today** | Approve | Open |
| DIFF-11 | AWS `iam-unused-credentials-not-disabled` (2) | "Passed", although the root user has `not_supported` as password state | Incomplete | Both engines call the item unknown; today a later step hides it; X-38. Every account has a root user, so **every scan shows this** | Name the root user in the condition of the rule file, so that it is secure. Other rules check the root user | Open |
| DIFF-12 | Google Cloud ruleset `cis-1.1.0`, two rules about DNS keys (2) | The two missing rule files are not mentioned | Every finding of this ruleset is incomplete | What was not evaluated is visible; X-25, X-30 | Take the two names from the ruleset, or write the files | Open |
| DIFF-13 | Azure ruleset `cis-1.2.0`, eight rules (8) | Entries outside of `rules` are ignored | They are shown as not evaluated | As DIFF-12; X-25 | Move the entries into `rules` | Open |
| DIFF-14 | All 838 rules (982) | "Not applicable" if the path of the rule was not collected | Incomplete | A path that does not exist is a gap ([evaluation](../RULE-FORMAT.md)); X-30 | Approve | Open |
| DIFF-15 | 46 AWS rules with an evidence policy (109) | "Passed" or "not applicable", although an item is unknown | Incomplete | Both engines call the item unknown; today a later step hides it; X-38 | Approve | Open |
| DIFF-16 | 14 rules with `empty` (54) | A missing value is secure | Unknown | For `empty`, no value is unknown; X-27 | Approve | Open |
| DIFF-17 | 26 AWS rules about policies and address ranges (288) | A statement or range without what the rule asks for is secure | Unknown | A value of the wrong type or no value is unknown; X-29 | Approve | Open |

Threat in one sentence for the three that matter most: DIFF-01 can leave a port that is open to the internet without a finding (repair: the paths), DIFF-09 and DIFF-10 hide missing backups and open network ACLs today (repair: the new engine).

## Not decided in both directions

43 of the 838 do not count as decided alike. For 38 of them a difference above is the reason: both outcomes occur, and the engines disagree. No data can decide the other five:

| Rule | Why |
|---|---|
| Aliyun `ram-user-unused-api-key`, `ram-user-unused-console-password`, `ram-user-with-old-api-key` | The path ends at the list of keys and not at a key, so both engines say unknown (X-37) |
| Kubernetes `daemonset-container-allowing-privilege-escalation` | A wrong name in the path: always insecure in both engines (X-37) |
| AWS `ec2-security-group-whitelists-non-elastic-ips` | Needs the address ranges of the user, which are empty here |

20 of 1,330 conditions were not both met and not met. Google Cloud: six about ports (DIFF-01). Kubernetes: three of the rule in DIFF-02 and in `-egress`, two of the rule with the wrong name. Aliyun: one of the keys.
AWS: `notNull`, `notEmpty` or `withKey` on an object that is always there when the rule asks (4), lists of addresses that are empty without the file of the user (3), and the list of AWS addresses in the US (1).

## What was repaired

Two clear faults of the new side against [RULE-FORMAT.md](../RULE-FORMAT.md). No rule file, ruleset or outcome was changed.

- A principal that is no text and no list (`{"AWS": null}`, a number) was "not public" and so secure. It is unknown now.
- A Region with a name that no Region can have ended the whole scan with exit code 106. Now the gap is recorded without the name.

## Points that were known before

| Point | Result |
|---|---|
| Root user in `iam-unused-credentials-not-disabled` | Confirmed, DIFF-11 |
| Five firewall rules of Google Cloud | Confirmed with the data of the real collector, DIFF-01 |
| Kubernetes: `daemonset-container-allowing-privilege-escalation`, three `rbac-*` | The first is the same in both engines (X-37); the others are DIFF-06 |
| Aliyun `ram-user-*`, `networkpolicy-unrestricted-cluster-network-ingress` | The first are the same in both engines (X-37); the other is DIFF-02 |
| A gap of `ec2` reaches `vpc` | Works: with that gap, 13 findings of `vpc` are incomplete |
| `versions` in `detailed.json` | DIFF-08 |
| Missing files of `cis-1.1.0` | DIFF-12 |
| A Google Cloud scan with the new engine once stopped without a visible error | **Not explained.** About 300 scans with other hash seeds and Python's checks for faults ended normally, but with stand-ins for parts of the Google libraries that do not load on the computer of the developer. `tests/engine_comparison/repeated_scans.py` repeats 200 scans with the full error output on GitHub. It has not run yet |

## How it works

- **Data:** for each condition, data in which this condition alone decides; the same with a missing value, with `null`, in turned order and as a list; nothing collected; no access; access to a part. Besides that, synthetic accounts
  from the real collectors (AWS, Azure storage, Google Cloud storage), and by hand the forms that the collectors of Google Cloud, Aliyun and Kubernetes write.
- **Limits:** the data follows the rule files. If a collector writes another form, only the accounts and the cases by hand show it, as for DIFF-01. The data is checked with the new engine, so a fault there can leave out a case;
  the numbers in the gate then go down, and it fails.
- **Gate:** it fails if a difference appears, changes or disappears, if a number changes, or if a reason has no decision here. It stays until ticket 100.
- **By hand:** `python -B -m tests.engine_comparison` prints the numbers, with `--record` it writes the list again; a new difference then has no reason and the gate refuses it.
- **A decision** is written into the last column: `Approved by the owner on YYYY-MM-DD`. After a repair the differences disappear, and their lines have to leave the list.
