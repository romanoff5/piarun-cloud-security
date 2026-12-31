# 37 — AWS rules: messaging and certificates

Status: done
Phase: PCI-06. Size: M. Blocked by: nothing; [108](108-shared-conditions.md) is done. Started by the owner on 2026-12-30, done on the same day with the operator `allowsEveryone` (E-73). X-90 is repaired, and X-89 and X-91 with [118](118-acm-ses-and-review-status.md).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** This is the first ticket with rules. After the replacement, and in its own commit, the rules for world-open policies of SNS, SQS and SES get the operator `allowsEveryone` (decision C). **Accounts can have more findings of level "danger", and fewer false ones.** Where this ticket says otherwise, the plan applies.

**Decided on 2026-12-29 (E-71):** of the [ten accepted samples](../../pci-06/samples.md), `sqs-queue-server-side-encryption-disabled` and `ses-identity-dkim-not-enabled` go in here unchanged.

## Goal

8 inherited rule files lose what is inherited; what we added or changed in them stays.

## Scope

- 8 are enabled by default, 0 are not.
- Batches of about ten rules, one commit each. IDs stay.

Not in scope: new coverage.

## Tests

- The rule cases of PCI-02, extended to rules that are not enabled by default.
- The comparison of [ticket 107](107-rule-reference.md) with the rules at `c1112d05d`.

## Acceptance

- No inherited condition or text is left.
- Every changed judgement is listed and approved.

## Rollback

Revert the commit of a batch. A ruleset only names rule files, so an older ruleset does not bring an old rule back.
