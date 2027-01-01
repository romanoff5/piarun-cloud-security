# 35 — AWS rules: storage and databases

Status: done
Phase: PCI-06. Size: M. Blocked by: nothing; [37](37-rules-messaging-compute.md) is done. Started by the owner on 2026-12-30, and done on the same day. Of X-93 to X-97, found on the way, All of them are repaired (E-74 to E-76).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** 23 files are written and 1 retired (decision A). Where this ticket says otherwise, the plan applies.

**Decided on 2026-12-29 (E-71):** of the [ten accepted samples](../../pci-06/samples.md), `s3-bucket-no-versioning`, `rds-snapshot-public` and `redshift-parameter-group-ssl-not-required` go in here unchanged. The levels of [L1 (EFS), L7 (RDS, Redshift) and L8](../../../docs/pci/PCI-06/RULE-LIST.md#questions-for-the-owner-approved) change here, in an own commit; EFS and MSK are own rules, so only their level in the rulesets changes.

## Goal

24 inherited rule files lose what is inherited; what we added or changed in them stays.

## Scope

- 23 are enabled by default, 1 are not.
- Batches of about ten rules, one commit each. IDs stay.

Not in scope: new coverage.

## Tests

- The rule cases of PCI-02, extended to rules that are not enabled by default.
- The comparison of [ticket 107](107-rule-reference.md) with the rules at `c1112d05d`.

## Acceptance

- No inherited condition or text is left.
- Every changed judgement is listed and approved.

**Result (2026-12-30):** 21 files are written anew, among them the three samples. `rds-instance-ca-certificate-deprecated` and `s3-bucket-no-default-encryption` were our own in text and condition already, and stay. One file is retired. What the rules ask is in the [requirement](../../pci-06/storage-requirement.md), and what the writer found in its [notes](../../pci-06/storage-notes.md).

## Rollback

Revert the commit of a batch. A ruleset only names rule files, so an older ruleset does not bring an old rule back.

## Comments

- 2026-12-30, X-98: the new rule `s3-bucket-world-policy-other`, with an exception of six inherited lines (E-77, E-78). Open points: [109](109-wildcards-of-actions.md), [110](110-s3-actions-not-confirmed.md), [111](111-s3-statements-of-several-kinds.md) (done, E-79), [112](112-allow-with-notprincipal.md).
