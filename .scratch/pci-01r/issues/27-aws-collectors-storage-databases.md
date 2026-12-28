# 27 — AWS collectors: storage and databases

Status: done
Phase: PCI-05. Size: L. Blocked by: [22](22-provider-runtime.md), [23](23-aws-authentication.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** Only the inherited part: 1,003 of 1,889 lines in 37 files. Own modules of these services move with ticket 24. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Independent collectors for S3, EFS, RDS, Redshift, ElastiCache, DynamoDB.

## Scope

- About 1,011 of 2,101 lines of facades and resources are inherited.
- One commit for each service. Fields come from the AWS API reference and from the needs of the rules.

Not in scope: new services.

## Tests

- Synthetic responses with two pages, denial, throttling and missing fields.
- Canonical comparison with the inherited collector.

## Acceptance

- Same resources, identifiers and gaps, or an approved difference.
- No new permission.

## Rollback

Switch back to the inherited implementation through the bridge; it stays for one release.

## Result (2026-12-28)

**Checks on Windows:** the whole test suite of 6,558 tests at `38bb0c2c2`: 6,552 passed. Four of the six failures need an environment that this computer does not have (symbolic links, SDKs of Azure and Google Cloud) and run in CI only. The other two, `test_a_synthetic_account[iam-bad]` and `[trails-bad]`, failed in the same way before this ticket and are repaired since the same day: the rules judged at a fixed moment, 2026-12-26 12:00, while the synthetic account counts its dates from today, so its resources seemed to get younger every day.
The test now uses the moment of the account. No recorded value changed, and it passes with the clock up to 400 days ahead. Rules in real scans use the real time and were never affected.
Ratchet, import boundaries, ledger, inherited lines, permissions and flake8 have no problems. Not run on Linux yet.

S3, EFS, RDS, Redshift, ElastiCache and DynamoDB are collected by independent code. Its author, a helper agent, had not read the inherited files; it worked from the [requirement](../../pci-05/storage-requirement.md) and the tests. Own parts were moved: policies, encryption and protection of buckets, RDS proxies, memberships and snapshot fields, tags of EFS.
There are 921 inherited lines less. The old files are removed, so the way back is a revert of the commits, the last one first.

| Commit | What |
|---|---|
| `4712d6392` | X-45 for ACM, CodeBuild, EMR, SES and SQS. Their collectors are replaced by tickets 28 and 29 |
| `621623803` | EFS |
| `f3dde2b52` | DynamoDB |
| `24275acfb` | Redshift |
| `956256290` | ElastiCache |
| `4f0e1eb7d` | RDS |
| `216014cf3` | S3 |
| `3ca2d9eae` | Repairs, see below |

**The replacement itself changes almost nothing.** 156 scans were compared before and after: a full account, answers with necessary fields only, throttled later pages, and every operation refused or failing on its own. Resources, gaps, requests and findings of the rule set `detailed` are equal, apart from these:

- S3 asks `sts:GetCallerIdentity` once less.
- A Redshift parameter without a value costs only the parameters of its group, not the group and those after it.
- If the list of RDS cluster snapshots fails, attributes of instance snapshots are no longer asked for in vain.

The published AWS policy is unchanged. The speed is unchanged.

**Repaired afterwards** (E-58), each with a gap that names the operation:

| ID | Before | After |
|---|---|---|
| X-45 | A refused detail lost all certificates, build projects, EMR clusters, mail identities, queues, DynamoDB tables or caches of a Region | The resource stays with its identifiers, and what is missing is unknown. The security groups name the VPC of a cache |
| X-54 | A throttled later page of the list of buckets lost all buckets | The longest list stays, and the inventory is marked incomplete |
| X-60 | One failed list of RDS snapshots lost the other one. Unreadable parameters lost the parameter groups after them | They cost only themselves |
| X-61 | A DynamoDB table without an ID or without its recovery setting lost the tables after it | It stays, and the setting is unknown |

**Accounts with such failures can have more findings.** No rule passes because of something that is unknown.

**For the owner, open:**

- X-58: repaired afterwards on 2026-12-28 (E-60). An RDS instance snapshot and a cluster snapshot with the same name in one VPC are both in the report. A private cluster snapshot could hide a public instance snapshot. **Such accounts can have more findings.**
- X-59: an EMR cluster can be shown in the VPC of another cluster.
- A DynamoDB table whose description is refused has an ID made from its name, because AWS gives the real one only in the description. In such a scan a saved exception does not match, and a comparison of two scans shows it as removed and new.
- A `SSEDescription` with the status `DISABLED` counts as encrypted in the report of DynamoDB. No rule reads it.
