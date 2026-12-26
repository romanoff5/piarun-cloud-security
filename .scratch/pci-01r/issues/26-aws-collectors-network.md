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

**Eight faults were repaired afterwards** by decision of the owner (E-57), in the commit "Ticket 26: eight collection faults are repaired". Accounts that AWS answers completely have the same results, apart from the cases in the last five rows.

| ID | Before | After |
|---|---|---|
| X-45 | A refused `ec2:DescribeVpcs` lost everything in VPCs, for seven services | The security groups name the VPCs, and what is in them is read and judged. On the synthetic account 45 findings of EC2, VPC and ELBv2 are reported again |
| X-54 | A throttled later page lost the pages before it, for the lists of every AWS service | They stay, with the gap |
| X-55 | A refused EBS setting lost the settings after it | It is unknown, and the others are read |
| X-50 | A protocol or ICMP type without a name lost the ACL or group and all after it | The report shows the number |
| X-51 | One page of Direct Connect connections, without a gap | Every page |
| X-52 | No listeners of Gateway Load Balancers, and always a gap | They are there, with their ARN as ID |
| X-56 | Secrets in user data that is compressed and encoded twice were missed without a word | They are found. Unreadable data is `undecodable` and never free of secrets |
| X-57 | Network interfaces had their ID as name | The tag `Name` |

**Accounts can have more findings.** No rule passes because of something that is unknown: checked with all 267 rules of the set `detailed` in 27 services with throttled pages. X-45 stays open for the services of tickets 27 to 29.
