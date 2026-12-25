# 57 — Google Cloud: rules

Status: needs-triage
Phase: PCI-09B. Size: L. Blocked by: [55](55-gcp-collectors-1.md), [56](56-gcp-collectors-2.md).
Approval: As for the foundation ticket.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

119 inherited rule files get independent conditions, texts and evidence policies.

## Scope

- Reasoned list as for AWS. IDs stay. Batches of about ten rules.

## Tests

- Four cases for each rule; canonical comparison.

## Acceptance

- No inherited condition or text is left.
- The artefact checks of the AWS gate pass for the distribution of this provider.

## Rollback

Select the former ruleset version.
