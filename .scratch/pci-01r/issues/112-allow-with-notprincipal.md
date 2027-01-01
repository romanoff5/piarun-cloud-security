# 112 — AWS: `Allow` with `NotPrincipal` in the rules for open policies

Status: done
Phase: PCI-06. Size: S. Blocked by: nothing. Started by the owner on 2026-12-31 (E-102).
Approval: the changed findings below are for the owner. Found by the independent review of X-98 on 2026-12-30 (E-78).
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

## Result (2026-12-31)

AWS says that the form is not supported, and not what a service does with it. Its page names no effect, and no other source was found that does. So the answer is "unknown", and the first question stays open. It needs a test in a real account, which is not allowed here.

| Place | Before | Now |
|---|---|---|
| Rules with `allowsEveryone` (IAM, S3, SES, SNS, SQS) | cannot be decided | the same |
| `policy_exposure.py`: secrets, Kinesis streams, event buses, MSK clusters | public | unknown |
| `public_policy.py`: REST APIs, OpenSearch domains | open, or closed if a condition names the caller | unknown |

- **An open statement beside it is still public**, and a named account of someone else is still listed as evidence.
- `Deny` with `NotPrincipal` is supported and opens nothing, as before.
- A conditional `Deny` for all but fixed callers still closes an API or a domain, whoever the unsupported statement lets in.
- An `Allow` without any principal is unknown, too. AWS does not accept one.
- **Changed findings.** For a resource whose only open statement has this form, `secretsmanager-secret-policy-public`, `kinesis-stream-open-to-everyone`, `eventbridge-bus-open-to-everyone` and `msk-cluster-policy-open-to-everyone` go from flagged to incomplete, and so do the rules about open REST APIs and OpenSearch domains. The rules about access from another account go from "not flagged" to incomplete. No finding becomes a pass.
- One sentence of `secretsmanager-secret-policy-public` said that the form is public. The rule writer changed it, see the [requirement](../../pci-06/unsupported-notprincipal-requirement.md).
- None of the 1,386 recorded findings differs, apart from the text of this rule.

## Rollback

Revert the commit.
