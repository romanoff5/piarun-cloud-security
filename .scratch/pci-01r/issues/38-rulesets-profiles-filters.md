# 38 — AWS rulesets, profiles, conditions and filters

Status: needs-triage
Phase: PCI-06. Size: M. Blocked by: [33](33-rules-iam-kms.md), [34](34-rules-network.md), [35](35-rules-storage-databases.md), [36](36-rules-logging.md), [37](37-rules-messaging-compute.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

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

Select the former ruleset version.
