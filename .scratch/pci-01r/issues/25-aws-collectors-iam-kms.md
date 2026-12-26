# 25 — AWS collectors: IAM and KMS

Status: done
Phase: PCI-05. Size: L. Blocked by: [22](22-provider-runtime.md), [23](23-aws-authentication.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** Only the inherited part: 590 of 1,334 lines in 14 files. Own modules of these services move with ticket 24. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Independent collectors for IAM, KMS.

## Scope

- About 614 of 3,449 lines of facades and resources are inherited.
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

## Result (2026-12-26)

**Checks on Windows:** the whole test suite of 6,299 tests, except six that cannot pass on this computer and run in CI only; the records of collection, report and evidence. Not run on Linux yet.

IAM and KMS are collected by independent code. Its author, a helper agent, had not read the inherited files; it worked from the [requirement](../../pci-05/iam-kms-requirement.md) and the tests. Own parts were moved. The inherited files are removed, so
the way back is a revert of the commits.

| Commit | What |
|---|---|
| `8887346fc` | KMS replaced |
| `508d094e5` | The published policy grants `iam:ListAttachedUserPolicies` and `iam:ListAttachedGroupPolicies`. The scanner always asked for them, but a role with only that policy was refused |
| `36ebabd99` | IAM replaced |
| `75818ab94` | X-45 repaired for IAM (E-54) |
| `548205fb4` | X-04 repaired (E-50, decision B) |

**The replacement changes no result:** resources, gaps, refusals and the number of requests are as recorded. One difference in the report: `Action` and `Resource` are lists also in a policy whose identity was not listed.

**Changed findings after the two repairs,** counted on the synthetic account:

| Case | Before | After |
|---|---|---|
| Nothing refused | `iam-managed-policy-no-attachments` never reported anything | It reports a customer policy that is attached to nothing |
| `ListUserTags` refused | All 12 users lost | They stay; ten rules report again |
| `ListRoleTags` refused | All 12 roles lost | They stay; seven rules report again |
| `GetPolicyVersion` refused | All 10 policies lost | They stay; five rules name them as unknown |

Rules about the content of a policy now judge unattached customer policies too, so an account with such policies can have more findings. On the synthetic account that is one more for `iam-managed-policy-allows-non-sts-action`, which is active only in the rule set `detailed`. The scan makes two more requests for each of them.

**New fields:** `tags_collection_status` (users, roles), `attachment_count`, `permissions_boundary_usage_count` (policies).

**Open, for the owner:** X-46, X-47, X-48 and X-49 in [DISAGREEMENTS](../../../docs/pci/PCI-02/DISAGREEMENTS.md). X-45 stays open for the other services.
