# 29 — AWS collectors: messaging, compute and certificates

Status: done
Phase: PCI-05. Size: M. Blocked by: [22](22-provider-runtime.md), [23](23-aws-authentication.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** Only the inherited part: 496 of 1,062 lines in 31 files. Own modules of these services move with ticket 24. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Independent collectors for SNS, SQS, SES, Lambda, EMR, ACM, Secrets Manager.

## Scope

- About 475 of 743 lines of facades and resources are inherited.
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

SNS, SQS, SES, EMR, ACM, Secrets Manager and Lambda are collected by independent code. Its author, a helper agent, had not read the inherited files; it worked from the [requirement](../../pci-05/messaging-requirement.md) and the tests.
Own parts were moved: the SQS and Secrets Manager facades, what a refused detail leaves (X-45), the fields of a certificate, the states of a secret, the judgement of its policy, the runtimes of Lambda and the evidence of an environment.
EventBridge, Kinesis and MSK, which ticket 24 had left behind, moved too. There are 479 inherited lines less. The old files are removed, so the way back is a revert of the commits, the last one first.

| Commit | What |
|---|---|
| `bf2f9fb98` | SNS |
| `f5a1f7d85` | SQS |
| `3d36e496a` | SES |
| `1bd32e359` | EMR |
| `60dffe0e5` | ACM |
| `903edd19b` | Secrets Manager |
| `471b2fe83` | Lambda |
| `3ea42d240` | EventBridge, Kinesis and MSK move to piarun |

**The replacement changes nothing in the findings.** 178 scans were compared before and after: generated and hand-written accounts, answers with necessary fields only, throttled later pages, and every operation refused or failing on its own. Resources, gaps, requests and findings of the rule set `detailed` are equal. The only difference:

- If the subscriptions of SNS fail, there is one gap for them. Before there was a second one, `ResourceFetchFailed.topics`, although all topics were read.

No new permission; the published AWS policy is unchanged. A refused detail of ACM, EMR, SES and SQS still costs only itself (X-45). No operation reads the value of a secret.

`secretsmanager/secrets.py` is gone; the code is in `secret_metadata.py`. Its entry in `READABLE_SOURCE` stays, because the audited upstream revision has the file and its lines must still be compared.

**Checks on Windows, on the last commit:** the whole suite of 6,702 tests: 6,698 passed, and four fail only on this computer (one in `test_m09b_security.py`, three in `test_m11_sdk_compatibility.py`), as before this ticket. The browser checks of the report, `flake8`, the ratchet, the import
boundaries, the ledger, the count of inherited lines with its self-checks, and the AWS policy have no problems. The speed scan sends 807 requests as before and is not slower. Not checked: Linux and CI, and a real AWS account.

**Found on the way, not repaired:** a full count of inherited lines gives 22 less than the record (`PCI-05` 18, `PCI-07` 4), already before this ticket. It shows only when a file with counting rules changes; the gate asks for a named adjustment then.

Repaired on 2026-12-29: the X-45 commit `4712d6392` had removed the 22 lines without an update of the record. No counting rule had changed, so no adjustment is needed.

**What is left in `ScoutSuite/providers/aws/facade`:**

| File | Why | Until |
|---|---|---|
| `base.py` | The table of services | [31](31-aws-catalogue-switch.md) |
| `utils.py` | The provider DigitalOcean uses it | A decision about that provider ([ticket 22](22-provider-runtime.md)) |
| `sagemaker.py` | Own code. With the resources of SageMaker and ECS and `secret_detection.py` it waits for a list of secret patterns of our own ([ticket 24](24-move-local-aws-modules.md)) | **No ticket yet** |

**For the owner, open** ([DISAGREEMENTS](../../../docs/pci/PCI-02/DISAGREEMENTS.md)). All are as before this ticket:

- X-59: an EMR cluster whose own group or subnets are unknown can be shown in the VPC of another cluster. The function is in `provider.py` and belongs to ticket 30.
- X-68: if AWS refuses EMR, the security group of a cluster can be reported as unused.
- X-69: some details of Lambda, SES and SNS that AWS refuses are shown as none. With a gap, and no rule is wrong.
- X-70: a function, topic, subscription or cluster without a necessary field costs others in its Region. With a gap.
