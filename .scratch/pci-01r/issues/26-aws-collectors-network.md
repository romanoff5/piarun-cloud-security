# 26 — AWS collectors: network services

Status: done
Phase: PCI-05. Size: L. Blocked by: [22](22-provider-runtime.md), [23](23-aws-authentication.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** Only the inherited part: 1,128 of 1,942 lines in 44 files, and 424 lines of lists in `ScoutSuite/data`. Own modules of these services move with ticket 24. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Independent collectors for EC2, VPC, ELB, ELBv2, Direct Connect, Route 53, CloudFront.

## Scope

- About 1,146 of 2,618 lines of facades and resources are inherited.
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

**Checks on Windows:** the whole test suite of 6,442 tests with `main` merged, except six that cannot pass on this computer and run in CI only. The speed test missed its limit while eight parts ran at once (26.3 of 25 s); alone it passes, and the old collectors are as fast (18.5 to 19.4 s). Not run on Linux yet.

EC2, VPC, ELB, ELBv2, Direct Connect, Route 53 and CloudFront are collected by independent code. Its author, a helper agent, had not read the inherited files; it worked from the [requirement](../../pci-05/network-requirement.md) and the tests. Own parts were moved.
The names of protocols and ICMP types come from IANA. The inherited files are removed, so the way back is a revert of the commits.

| Commit | What |
|---|---|
| `5bb6d7e13` | Direct Connect |
| `a94688718` | Route 53 |
| `65e16a421` | CloudFront |
| `d37f629d9` | Classic Load Balancers |
| `872e599b9` | Application, network and gateway load balancers |
| `a295137e7` | EC2, VPC and the lists |

**The replacement changes no result.** 73 scans were compared before and after: a full account, answers with necessary fields only, throttled later pages, and every operation refused or failing on its own. Resources, gaps, numbers of requests and findings of the rule set `detailed` are equal. The published AWS policy is unchanged.

EC2 and VPC are one commit, because they share the facade. A test that names the CloudFront facade fails between `65e16a421` and `a295137e7`, which repairs it.

**Differences:**

- Names of networks from `--ip-ranges` are remembered for one scan and no longer for the whole process (X-53).
- Messages of failed requests in the log have a new wording. The reason codes of gaps are the same.
- User data with `=` in the middle of its Base64, which AWS does not return, is `undecodable`. It was decoded to nonsense.

**Open, for the owner,** each with a recommendation in [DISAGREEMENTS](../../../docs/pci/PCI-02/DISAGREEMENTS.md): X-45 for `ec2:DescribeVpcs`, X-50, X-51, X-52, X-54, X-55, X-56 and X-57. Today's behaviour stays until then. Each one leaves a gap, except X-51, X-56 and X-57.
