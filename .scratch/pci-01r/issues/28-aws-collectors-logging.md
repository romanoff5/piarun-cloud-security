# 28 — AWS collectors: logging and configuration

Status: done
Phase: PCI-05. Size: M. Blocked by: [22](22-provider-runtime.md), [23](23-aws-authentication.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** Only the inherited part: 440 of 1,002 lines in 22 files. Own modules of these services move with ticket 24. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Independent collectors for CloudTrail, CloudWatch, Config, CloudFormation, CodeBuild.

## Scope

- About 456 of 1,024 lines of facades and resources are inherited.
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

**Checks on Windows:** the whole test suite of 6,622 tests ran at `16c0fdd37`: 6,616 passed. Four of the six failures need an environment that this computer does not have (symbolic links, SDKs of Azure and Google Cloud) and run in CI only.
The other two were gates that had to follow this ticket, a count of requests and the name of a moved file. `161d06005` does that, and both files pass; the suite was not run as a whole again.
Ratchet, import boundaries, ledger, inherited lines, permissions and flake8 have no problems. Not run on Linux yet.

CloudTrail, CloudWatch, AWS Config, CloudFormation and CodeBuild are collected by independent code. Its author, a helper agent, had not read the inherited files; it worked from the [requirement](../../pci-05/logging-requirement.md) and the tests.
Own parts were moved: the event history of the root user, status and selectors of trails, the judgement of data events, the CloudWatch lists and alerting, and the configuration recorders. There are 405 inherited lines less. The old files are removed, so the way back is a revert of the commits, the last one first.

| Commit | What |
|---|---|
| `3256ff738` | CodeBuild |
| `3f5d54d08` | CloudFormation |
| `7ea3d6ab6` | AWS Config |
| `97f9fdf23` | CloudWatch |
| `aae3edcef` | CloudTrail |
| `16c0fdd37` | The line scenarios use files that stay |
| `161d06005` | Two gates follow: the record of the default output and the check for silent empty lists |

**The replacement changes nothing in the results.** 59 scans were compared before and after: a full account, answers with necessary fields only, throttled later pages, and every operation refused or failing on its own. Resources, gaps and findings of the rule set `detailed` are equal in all of them. The differences:

- CloudFormation asks `DescribeStacks` once for a stack, not twice.
- If the description of a CloudFormation template or another part outside of its resources contains the word `DeletionPolicy`, the report no longer shows that part as the deletion policy of the stack.
- If `DescribeStacks` fails, the list of errors has one message less for each stack, because there is one request less. The gap is the same.

No new permission; the published AWS policy is unchanged. A refused detail of a CodeBuild project still costs only itself (X-45).

Two own methods that were longer than the limit are split and need no allowance any more. `get_recent_root_write_events` moved with its text unchanged and keeps its allowance.
The facades of three services are called `CloudFormationFacade`, `CloudWatchFacade` and `CodeBuildFacade` now, because the bridge finds classes by name and the resources have the short names.

**Repaired afterwards** (E-59 and E-61, [requirement](../../pci-05/logging-requirement.md), section 6):

| ID | Before | After |
|---|---|---|
| X-62 | A stack without `DriftInformation` or a trail without `S3BucketName` lost those after it. A trail without `IncludeGlobalServiceEvents` ended the evaluation of all trails | They cost no other resource, and the value is unknown. Whether global services are recorded once or twice is unknown only if it depends on such a trail |
| X-63 | The deletion policy of a stack was `true` if AWS refused the template and `false` for every template in YAML | It is unknown, also if a function decides it. The page says so |
| X-64 | A failed later page of a CloudWatch list lost the pages before it | They stay, and the list is marked incomplete as before. A security event without a filter is unknown then, so none of the 14 rules `logs-no-alarm-*` reports it by mistake |
| X-66 | If AWS refused `DescribeTrails` in a Region, global services could be shown as recorded by no trail, or not twice, because the trails of that Region were not counted | Both are unknown then, unless enough trails were read that record these events |
| X-67 | If AWS refused `DescribeStacks`, a stack was shown without termination protection, notifications and role | All three are shown as unknown |

The 37 scans of the three services were compared again. After X-66 and X-67, the 26 scans of CloudFormation and CloudTrail were compared once more; only the four with a refused or failing `DescribeStacks` or `DescribeTrails` differ. Nothing else changed, no rule passes because of something that is unknown, and no permission is new.
Accounts with missing fields can have more findings, because their stacks and trails are evaluated now.
The whole test suite ran on Windows after each of the two steps, the last time with 6,705 tests: 6,701 passed, and the four failures are those of this computer that are named above. Not run on Linux yet.

**For the owner, open** ([DISAGREEMENTS](../../../docs/pci/PCI-02/DISAGREEMENTS.md)), as before this ticket:

- X-65: two metric filters with the same name from the same millisecond share an ID, so one is missing without a gap. Unlikely, and another ID would break saved exceptions.

A limit, not a fault: if a scan is restricted to Regions that do not include the home Region of a trail, that trail is only a link and is not counted.
