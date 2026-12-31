# 112 — AWS: `Allow` with `NotPrincipal` in the rules for open policies

Status: needs-triage
Phase: PCI-06. Size: S. Blocked by: nothing. Waits for the owner's word.
Approval: none for the work. Found by the independent review of X-98 on 2026-12-30 (E-78).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What is open

[X-100](../../../docs/pci/PCI-02/DISAGREEMENTS.md). The rules that ask with `allowsEveryone` answer "cannot be decided" for a statement with `NotPrincipal` and `Allow`, so the check is incomplete and not passed. `piarun/providers/aws/resources/policy_exposure.py` calls the same form public. It was so before X-98.

AWS says that `NotPrincipal` has to be used with `Deny`, and that it is [not supported with `Allow`](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_notprincipal.html). **What Amazon S3, SES, SNS and SQS do with such a policy is not known here:** whether they refuse to save it, ignore the statement, or let in everyone but those named. That is the first question of this ticket. "Cannot be decided" can be the right answer.

## Goal

The same answer everywhere, with its source, for all rules with this operator and for `policy_exposure.py`.

## Tests

`Allow` and `Deny` with `NotPrincipal`, with and without a condition that limits who it is, and a form that cannot be read.

## Acceptance

Every changed finding is listed and approved by the owner.

## Rollback

Revert the commit.
