# 31 — Controlled default switch and retirement decision

Status: needs-triage
Isolated status: blocked by ticket 30 (activation and supported-distribution inclusion), ticket 49, the open dispositions of [ticket 02](02-coverage-requirements.md) and a separate owner decision. Inactive source integration (2027-01-02 owner decision) does not authorise a default switch.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [30](30-integrate-opt-in.md), [AWS independence gate](../../pci-01r/issues/49-aws-gate.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Formally gated by ticket 49 for production activation, default switch and retirement. Requires normal shared integration and applicable owner acceptance.

## Scope

Review coverage before changing the default. Agree fallback window, compatibility reader and exception history, and stable install selection/rollback after owner approval.

## Evidence and tests

Compare synthetic legacy/new runs for default service and historically tested profiles. Capture production-ready limitations and version metadata. Assess runtime retirement separately when fallback evidence is complete.

## Acceptance

Record explicit owner decision, gate 49 pass, integration evidence, supported cloud/modes, atomic rollback and immutable past outputs. No retirement or licence change without its separately recorded decision.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.
