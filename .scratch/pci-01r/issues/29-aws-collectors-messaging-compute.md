# 29 — AWS collectors: messaging, compute and certificates

Status: needs-triage
Phase: PCI-05. Size: M. Blocked by: [22](22-provider-runtime.md), [23](23-aws-authentication.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Independent collectors for SNS, SQS, SES, Lambda, EMR, ACM, Secrets Manager.

## Scope

- About 475 of 743 lines of facades and resources are inherited.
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
