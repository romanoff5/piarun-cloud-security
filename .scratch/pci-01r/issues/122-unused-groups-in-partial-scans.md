# 122 — AWS: a security group is unused only if every possible user was read

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-99).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Before and after

[X-123](../../../docs/pci/PCI-02/DISAGREEMENTS.md), rule `ec2-unused-security-group`, level "warning".

| Group | Scan | Before | After |
|---|---|---|---|
| No known user | EMR, CodeBuild or Lambda not selected | Unused, complete proof | Unknown, the finding is incomplete and names the services |
| No known user | Everything read | Unused | The same |
| Known user | Any | Not flagged | The same |
| Default group | Any | Not flagged | The same, and no gap for this rule |

A Region that does not have a service, and a list that was read and is empty, are no gaps.

## Why

"Nothing uses this group" is a claim about everything that can use it, and the advice is to delete the group. A function or a build project names its groups without having a network interface, so EC2 alone cannot show the use. E-97 decided this for default groups and E-98 for groups with an open port. Now the three rules mean the same by "not read", and the step is shorter.

**Consequence:** a scan with `--services ec2` finds no unused group any more. It says which services are missing. Scan `ec2`, `emr`, `codebuild` and `awslambda` together, or all services.

## How

Only the step `piarun/providers/aws/steps/group_usage.py` changed. The rule already asks for `usage_inventory_status`, so its condition and proof stay. The separate writer checked its texts, also "a service outside of the scan", and found that they still fit ([notes](../../pci-06/port-in-use-text-notes.md)).

The page of a group without a known user names the services that were not read, now also in a scan of a few services.

## Tests

The synthetic network account scanned only EC2 and VPC, so its unused group was unknown. It scans EMR, CodeBuild and Lambda now, too, with nothing that uses the group. The recorded outputs have three more services because of that; the EC2 findings are the same.

## Limits

- Other services can keep the ID of a group while nothing of them runs, for example AWS Batch, AWS Glue and Amazon ECS. The scan does not read these settings. The text of the rule says that a service outside of the scan may refer to the group; the advice does not name them.
- No live account was scanned.

## Rollback

Revert the commit.
