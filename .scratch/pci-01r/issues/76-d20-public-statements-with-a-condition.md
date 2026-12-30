# 76 — D-20: public bucket policies with a condition are skipped

Status: done
Phase: PCI-02A. Size: S. Blocked by: [70](70-d17-large-report-does-not-open.md).
Approval: the owner's decision of 2026-12-25 on X-12, see [E-27](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The rules for public Get, List, Put and Delete skipped every statement with a condition, also one that limits nobody, such as "only with TLS".

## Scope

- New operator `allowsEveryone`. It follows the definition of "public" of AWS: only a fixed value of a key that names the caller or its network limits a statement.
- A wildcard after a fixed account or organization counts as a limit, although AWS calls some of these public. `s3-bucket-effective-public-exposure` shows the answer of AWS.
- Since 2026-12-30 (E-73), a wildcard for the Region before a fixed account is a limit too, with `ArnEquals` and `ArnLike` only.
- Not in scope: the rule for all actions and the rules for SNS, SQS, SES and IAM, which keep their own list of keys (X-11).

## Tests

- `tests/test_pci02a_public_statements.py`; the case in `tests/contract/cases/s3.py` has no exception any more.

## Acceptance

- Statements that are limited to an endpoint, a VPC, an organization or an address range are not flagged.

## Rollback

Revert the commit; nothing else depends on it.
