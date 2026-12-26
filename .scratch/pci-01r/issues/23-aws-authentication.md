# 23 — AWS authentication

Status: done
Phase: PCI-05. Size: M. Blocked by: [22](22-provider-runtime.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-26](../../pci-05/spec.md) (E-47):** 80 of 106 lines are inherited. Where this ticket says otherwise, the plan applies, also for the way back.

## Goal

Credentials are obtained by independent code with the same options.

## Scope

- Every source that the command line offers today: profile, keys, session token, role, default chain.

## Tests

- Each source is mocked. No real credential store or metadata service is touched.

## Acceptance

- Same flags, same errors, same exit code 101.
- No credential value reaches logs or results.

## Rollback

Revert the commit.

## Result (2026-12-26)

[Requirement](../../pci-05/sign-in-requirement.md). The code is by a session that has not read the inherited files.

- `piarun/providers/aws/sign_in.py` signs in; `aws/authentication_strategy.py` is a thin adapter to it. Same options, order of sources, errors and exit code 101. The command line has no option for a role: a role comes from the profile, as before.
- **New:** if the text of a sign-in error contains the given keys, a token or a signature, `***` stands there. Before, the text of the SDK went to the console as it was. For a profile or the default chain the values
  are not known, so they are found by the places where AWS and the HTTP library quote them.
- `format_arn` has five parameters and not six: the caller writes `type/id`. All 24 ARNs are the same.
- **Found by a test:** `tools/aws_minimal_policy.py` looked only at `ScoutSuite/providers/aws`. The published IAM policy would have lost `sts:GetCallerIdentity` and `ec2:DescribeRegions`. It now reads `piarun/providers/aws` too.
- **Repaired:** the sample G-18 in `tests/gap_samples.py` failed since ticket 22, because it replaced a function under a name that did not exist any more. The product was not concerned.

**Checks:** 56 records of collection, default outputs, failure, mapping and speed tests without a new recording. All other test files ran too. Not passed, for reasons of the local computer: three SDK tests (old local packages),
one test of symbolic links (rights) and two with names that are too long for Windows.

**X-44 is repaired** (E-53). Before, half of an AWS key selected the default credentials of the computer, which can belong to another account. Now the scan ends with exit code 101 before any request. The same for a session token without a key.
A script that gave half of a key by mistake and relied on the default credentials stops now; it has to leave the key out.

**Open:** X-45, for the owner.

**Limits:** Windows and Python 3.14 only, not run on Linux yet.
