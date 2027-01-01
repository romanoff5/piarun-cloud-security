# 126 — AWS IAM: alternative statements, permissions boundaries and FIDO devices

Status: done
Phase: before the [AWS gate](49-aws-gate.md). Size: M. Blocked by: nothing. Started by the owner on 2026-12-31 (E-102).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## X-46: statements of one policy are alternatives

If one policy allows the same action on the same resource with MFA in one statement and without a condition in another, nobody needs MFA. The report showed the condition of the first statement.

- An entry of `iam.permissions`, and of the identities of an S3 bucket, keeps `condition` if all statements share it.
- If they differ, `condition` is `null` and the new field `conditions` lists each one, with `null` for a statement without a condition. A reader of the old field alone sees no requirement that does not exist.
- The page says "Any one of them is enough" and prints each condition. Before, it printed `[object Object]` for a condition. The column "Condition?" of a bucket says true only if every statement has one.
- A denial has its own entry and is no alternative of a permission, as before.

## X-47: a permissions boundary grants nothing

`ListEntitiesForPolicy` lists identities that use a policy as a boundary together with those that have it.

- If AWS counts both uses, the scan asks once more with `PolicyUsageFilter=PermissionsPolicy` ([API](https://docs.aws.amazon.com/IAM/latest/APIReference/API_ListEntitiesForPolicy.html)). It is the same operation, so no new permission is needed. With one use alone the counts of `ListPolicies` are enough.
- An identity with the boundary alone stays in `attached_to` with `boundary_only: true`, so nobody takes the policy for unused. It gets no entry in the permissions, in the policies of the identity or in the lists of a bucket.
- If the second answer is refused, `boundary_only` is `null`: the identity gets no permission in the report, and the refusal is a gap.
- `support_access` does not count a boundary as access to AWS Support any more. A boundary alone gives "not attached", an unknown use "unknown".

## X-49: FIDO devices

- The ARN of a passkey or security key begins with `u2f/`, that of a virtual device with `mfa/`. A hardware TOTP token has no ARN. Every ARN counted as virtual before.
- `mfa_active_hardware` of a user is true now with a passkey or security key and no virtual device. This is how [Security Hub](https://docs.aws.amazon.com/securityhub/latest/userguide/iam-controls.html) counts for the root user (IAM.6).
- **It is no proof of a physical key.** AWS has [synced passkeys](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_mfa.html) too, which a password manager keeps, and the ARN is the same. So the new field `mfa_device_types` names the type, and the page says what is not known. `GetMFADevice` returns certifications that could tell more, but it needs a new permission. It is not used.
- A type that is not known here gives `null` and not a wrong "no".

## What changed in the recorded scans

New fields only: `mfa_device_types`, and the count of boundary uses that the synthetic account now returns as AWS does. No finding, status or number differs in 1,386 records.

## Limits

- **Statements are alternatives only if the action and the resource are the same text.** `s3:*` without a condition beside `s3:GetObject` with MFA has an entry of its own, so the entry of `s3:GetObject` shows MFA alone. The page says that a wider statement can allow the same. No rule reads these entries. Found by the review.
- The first list and the second one are read one after the other. A change in between can show an identity as "boundary only" that got the policy in this moment.
- Reports from before have neither mark; for them the number of attachments decides, as before.
- Found, not repaired: X-126, names on the page of permissions.

## Rollback

Revert the commit.
