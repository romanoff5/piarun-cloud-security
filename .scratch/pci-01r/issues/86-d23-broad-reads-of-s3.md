# 86 — D-23: broad reading rights for S3 are compared as text

Status: done
Phase: PCI-02A. Size: S. Blocked by: -.
Approval: the owner, 2026-12-25 (E-31).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

`ec2-running-instance-role-broad-s3-read-candidate` (warning) flags a role that can read or list the objects of any bucket, however the policy is written, and nothing else.

## Scope

- `ScoutSuite/providers/aws/resources/iam/p3d_s3_grants.py`: an action is broad if its pattern matches `s3:GetObject`, `s3:GetObjectVersion`, `s3:ListBucket` or `s3:ListBucketVersions`. So `s3:G*` is
  flagged, and `s3:GetBucketLocation` is not.
- A resource is broad as before, and also if its pattern matches a bucket or object of any name, such as `arn:aws:s3:*`.
- Not in scope: which buckets exist, and what limits the role elsewhere. The finding stays a candidate.

## Tests

- `tests/test_pci02a_broad_reads.py`: 17 of 50 tests failed with the former code.

## Acceptance

- X-20 is marked as repaired. Fewer and more findings are possible; the text of the rule names the new meaning.

## Rollback

Revert the commit.
