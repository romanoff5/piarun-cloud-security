# List of the AWS rules

[`rule-list.csv`](rule-list.csv) has one row for each AWS rule ID with its arguments: what makes an item insecure, the public source, the level and the reason for it. [Ticket 32](../../../.scratch/pci-01r/issues/32-rule-list-and-texts.md), 2026-12-29.
396 rows for 342 rule files. `tests/test_aws_rule_list.py` compares it with the rulesets, so a new rule needs a row.

| Column | Meaning |
|---|---|
| `plan` | `keep`: our own rule, not written anew. `write`: inherited, written anew by the ticket. `retire`: removed by the ticket (E-68, decision A) |
| `insecure_when` | The requirement in one sentence. For our own rules it is the title of the rule |
| `source` | The page that a reader can check it with |
| `level` | In the ruleset `default`, or in `detailed` if `default` has no such entry. `other_rulesets` names those with another level |
| `reason` | Why this level, see below |
| `proposed_level`, `question` | Where level and reason do not fit together. The owner decides |

## Reasons for a level

A level says how much is still between the configuration and the damage. It does not say how likely an attack is, or how valuable the resource is: the scan cannot know that.

| Level | Reason | Meaning |
|---|---|---|
| **danger** | `D-OPEN` | Everyone on the internet, or every AWS account, can reach, read, change or use it |
| | `D-TAKE` | It gives control of the account or of another identity, or leaves that control without the protection that it needs |
| | `D-LEAK` | Data or credentials are where others can read them, at rest or on the way |
| | `D-BLIND` | There is no record of what happens, or nobody could notice that it was changed |
| | `D-LOSS` | Data or a name can be lost for good |
| | `D-FLAW` | A known fault in software stays open |
| **warning** | `W-LAYER` | One protection is missing or weak. A second fault is needed for damage |
| | `W-WATCH` | A log, scan, alarm or contact is missing or incomplete, while others can still notice |
| | `W-RECOVER` | An outage or a deletion would last longer or cost more |
| | `W-LEFT` | Something unused or outdated is still there |
| | `W-BROAD` | More is allowed than most need. It is not shown that everyone can use it |
| **review** | `R-INTENT` | It can be exactly what the organization wants. Only it can say so |
| | `R-PATH` | A possible path through several resources, which the scan has not proven |
| | `R-LOOK` | The value alone does not decide it. A person has to look at a place that the scan cannot see (E-94) |

## Questions for the owner: approved

1 row has a level that does not fit its reason, of 50 at first: `iam-unused-credentials-not-disabled` with 45 days, which only a profile of our own has, so it stays. **The owner approved all eight proposals on 2026-12-29 (E-71).** Each level changes in the product in the ticket of its row, as an approved difference. **Done:** the rows of the tickets 33 to 36, which have no proposal in the list any more. Lower levels hide nothing: the finding stays, with the same items. The comparison value is the severity of the matching control of
[AWS Security Hub](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-controls-reference.html), read on 2026-12-29. The proposals are for `default` and `detailed`, and were for `cis-1.2.0`, which ticket 38 retired; our own profiles keep their levels.

| ID | Rules | Today | Approved | Why | Ticket |
|---|---|---|---|---|---|
| L1 | `ec2-ebs-volume-not-encrypted`, `ec2-ebs-snapshot-not-encrypted`, `efs-filesystem-not-encrypted`, `cloudtrail-no-encryption-with-kms` | danger | warning | The same fault is "warning" for RDS, Redshift, DocumentDB, Kinesis and OpenSearch. Security Hub: medium (EC2.3, EFS.1, CloudTrail.2) | 34 (EBS), 35 (EFS), 36 (CloudTrail) |
| L2 | The password policy, 8 rows: minimum length and reuse; expiration (2) and kinds of characters (4) | danger | warning for the first two, review for the other six | [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html), section 3.1.1.2, forbids both a regular change and required kinds of characters. CIS 1.2.0 still asks for them, so the organization decides. Security Hub: medium and low (IAM.7, IAM.15 to IAM.17) | 33 |
| L3 | `iam-root-account-used-recently`, `iam-unused-credentials-not-disabled` (2), `iam-user-no-Active-key-rotation`, `iam-user-with-managed-policies`, `iam-assume-role-no-mfa` | danger | warning | Good care, but nobody gets in by it alone. Our own rule for root activity is "warning". Security Hub: medium (IAM.3, IAM.8) | 33 |
| L4 | `iam-*-policy-allows-non-sts-action` (4), `cloudformation-stack-with-role`, `route53-domain-transferlock-not-authorized`, `ec2-instance-type-*` (2) | danger, the last two warning | review | They describe a choice. AWS even recommends a service role for stacks (CloudFormation.4), and some top-level domains offer no lock at all | 33, 34, 36 |
| L5 | 14 `logs-no-alarm-*` | danger | warning | They look at the text of a filter only (X-85). Our own `cloudwatch-security-metric-alerting-missing` is "warning". Security Hub: low (CloudWatch.1 to CloudWatch.4, CloudWatch.14) | 36 |
| L6 | `ec2-security-group-whitelists-aws`, `-unknown-aws`, `-unknown-cidrs`, `-non-elastic-ips` | danger | warning | A named network is not everyone. Also an own Elastic IP address is in a range of AWS. What is open to everyone has its own rules with "danger" | 34 |
| L7 | `elb-older-ssl-policy`, `elbv2-http-request-smuggling`, `rds-instance-single-az`, `redshift-cluster-no-version-upgrade` | danger | warning | `elbv2-older-ssl-policy` is already "warning". The others need a second fault, or concern an outage. Security Hub: medium (ELB.4, RDS.5, Redshift.6) | 34, 35 |
| L8 | `redshift-cluster-publicly-accessible`, `msk-cluster-publicly-accessible` | warning | **danger** | The same fault is "danger" for RDS. Security Hub: critical (Redshift.1, MSK.4, RDS.2). **Accounts can get more findings of level "danger"** | 35 |

`efs-filesystem-not-encrypted` and `msk-cluster-publicly-accessible` are our own rules. Only their level in the rulesets changes, not the rule files.

`s3-bucket-AllUsers-read` became "danger" in ticket 35, by E-68.

Some levels stay above those of Security Hub on purpose: a user without MFA (IAM.5, medium), a changed log file that nobody can notice (CloudTrail.4, low), unencrypted listeners (ELB.1, medium) and a database without any backup (RDS.11, medium). The reason in the list says why.

## Sources and their terms

What may be taken from a source is in the [plan](../../../.scratch/pci-06/spec.md#terms-of-the-sources). Read on 2026-12-29:

| Source | Version | Used for |
|---|---|---|
| AWS documentation, `docs.aws.amazon.com` | Not versioned; "latest" on the day above. CC BY-SA 4.0 | Facts and links for all rows |
| AWS Security Hub user guide, part of it | Same | Severity as a comparison for the levels, not as their source |
| NIST SP 800-63B-4 | Page of 2025-08-26 | Question L2 |
| CIS Amazon Web Services Foundations Benchmark | 7.1.0 by control number. Old versions are not supported (E-91) | Mappings. No text. Not opened for this list |

**Limits**

- The sources of inherited rules come from the rule cases of PCI-02 and ticket 107, where they were chosen for the expected outcome. Those of our own rules are the references in the rule files. 14 own rules have no reference and 8 name only the start page of the documentation: for these 22 a page was found and read now, and the rule files do not name it yet. The other pages were not opened again.
- `iam-role-service-trust-missing-source-scope`: the page recommends the conditions for policies of resources. That it also holds for the trust policy of a role is our conclusion.
- For some own rules, mostly about delegation, Network Firewall and IAM Identity Center, the page describes the field or how a policy is evaluated, and not a recommendation. The requirement is our own there.
- Severities of Security Hub were read for the controls that are named here, not for all rules.
- Whoever wrote this list had read the conditions of the inherited rules, and not their texts. `insecure_when` was searched for copied texts: no hit.
