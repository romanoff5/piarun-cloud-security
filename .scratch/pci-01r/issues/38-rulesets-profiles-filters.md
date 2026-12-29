# 38 — AWS rulesets, profiles, conditions and filters

Status: needs-triage
Phase: PCI-06. Size: M. Blocked by: [33](33-rules-iam-kms.md), [34](34-rules-network.md), [35](35-rules-storage-databases.md), [36](36-rules-logging.md), [37](37-rules-messaging-compute.md).
Approval: owner, 2026-12-29 (E-68), with the [plan](../../pci-06/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

**Since the [plan of 2026-12-29](../../pci-06/spec.md) (E-47, E-68):** The 15 condition and filter files are in [ticket 108](108-shared-conditions.md). Here are the 4 rulesets with 4,468 inherited lines; the check of `aws-security-focused-2026-11`; `s3-bucket-AllUsers-read` as "danger" (X-13, decision F); the move of the whole rule folder to `piarun/providers/aws/rules` and the counting of lines (decision D); and five inherited helpers in `tools/`: `format_findings.py`, `gen-tests.py`, `sort-ruleset.py`, `update-aws-ips.sh`, `utils.py`. Where this ticket says otherwise, the plan applies.

## Goal

The remaining 19 inherited AWS rule data files are replaced, and 1 uncertain ruleset is resolved.

## Scope

- 4 rulesets and 15 shared condition and filter files.
- Default, detailed and CIS profiles from the rule list. Only control numbers of CIS, no text.

## Tests

- Same enabled rules, levels and arguments, or approved differences.

## Acceptance

- Profiles of saved reports are still recognised.

## Rollback

Revert the commits, the last one first.
