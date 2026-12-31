# 120 — AWS: a default security group without a known user is not always unused

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-97).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-121](../../../docs/pci/PCI-02/DISAGREEMENTS.md), rule `ec2-default-security-group-in-use`. It is about default groups that still have their initial rules.

| Default group with its initial rules | Before | After |
|---|---|---|
| Something that was read uses it | Finding | Finding, also if something else was not read |
| Nothing is known to use it, and everything was read | Secure | Secure |
| Nothing is known to use it, and something that can use it was not read | **Secure, with a complete proof** | Unknown. The finding is incomplete, and names the service |

## What can use a group

| Read | Service that the report names |
|---|---|
| Network interfaces | `ec2` |
| Functions | `awslambda` |
| List of projects, details of a project | `codebuild` |
| List of clusters, details of a cluster that has not ended | `emr` |

Load balancers, databases, caches and mount targets always have a network interface, so the interfaces stand for them (X-68). Only the groups of the same Region are concerned. A Region that a service does not have, and a list that was read and is empty, are no gap.

## How

A step after the collection gives every group `default_group_use`: `known`, `none`, `unknown`, or `not_applicable` for a group that is not a default one or has lost its initial rules. The proof of the rule does not accept `unknown`. The conditions stay. `usage_unread_services` names the services; the page of the group shows it, and so does the evidence of the finding.

`usage_inventory_status`, which `ec2-unused-security-group` asks, does not change. With it, a default group would have made that finding incomplete, although it never reports default groups.

## A scan of some services only

There was no written rule for this question. The rules that already depend on a second service agree: without it, the outcome is unknown (roles without instances if EC2 was not selected, logs of S3 objects without CloudTrail, monitoring of databases without CloudWatch). It is the same here: **a service that was not selected was not read.** It is no gap of that service, because nobody asked for it.

So a scan of EC2 and VPC alone says "incomplete" for this rule if a default group has its initial rules and no known user. An account that kept its default networks has such a group in every Region.

## A default group without its initial rules

It stays secure, also if something was not read: this rule does not report it, whoever uses it. AWS advises to remove these rules, and an account that did so would otherwise be incomplete after every refused list.

## Other rules that conclude something from absent users

| Rule | Result |
|---|---|
| `ec2-unused-security-group` | Right for the six reads above. Wrong if a service was not selected: X-123, open |
| `ec2-security-group-opens-known-port-to-all-in-use`, `...-not-used`, only in `detailed` | The same fault: X-122, repaired by [ticket 121](121-open-ports-and-unknown-use.md) |
| `ec2-security-group-all-egress-to-world` | If the instances were not read, the proof says "not applicable" and not "unknown". The finding was incomplete all the same, because the refused list is a gap of EC2 |
| `wafv2-web-acl-unassociated` | Asks whether every association was read. Read from the code |
| `iam-ec2-role-without-instances`, `vpc-default-with-igw-and-no-network-interfaces-review` | Ask whether everything was read. Read from the code, and the second one shown with refused interfaces |
| `iam-group-with-no-users`, `iam-managed-policy-no-attachments` | A list that was not read has no value there, and the proof asks for one. Read from the code |
| `vpc-network-acl-not-used`, `acm-certificate-with-close-expiration-date`, `secretsmanager-secret-unused` | AWS gives the use with the resource itself, so there is no second list |

## Who wrote what

The separate writer changed the proof of the rule, from a [requirement](../../pci-06/default-group-use-requirement.md), with [notes](../../pci-06/default-group-use-notes.md). It had also found the fault. The step, the tests and the texts here are from the session that wrote the requirement.

## Limits

- If a function or cluster was read but could not be joined with its group, because its data are damaged, the scan has a gap, and this rule does not know of it.
- A saved report gets the new field when its rules run again. If it does not say whether the interfaces were read, the use is unknown.
- No live account was scanned.

## Rollback

Revert the commit. The field and the proof that asks for it belong together.
