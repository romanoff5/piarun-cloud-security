# 38 — AWS rulesets, profiles, conditions and filters

Status: done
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

## Result (2026-12-31)

- `default`, `detailed` and `filters` have new texts by the separate writer and otherwise the same content. `cis-1.2.0` is retired (E-91). `detailed` has six more rules (E-90).
- `aws-security-focused-2026-11` is our own file: it was made on 2026-11-01, and what it shares with inherited files is names of fields, single values and brackets. It stays as it is.
- The folder is `piarun/providers/aws/rules`. Own files that no decision changed are byte for byte the same.
- Saved reports keep the name of their ruleset. It is a text in the report and no path, also for `cis-1.2.0`.
- Inherited lines: PCI-06 6,891 before, 5,681 without the old CIS versions and with the new texts, 0 after the move; all phases 47,888 before, 38,188 after both tickets. **The 5,681 lines of the move are no replaced code:** only the format, addresses of AWS, names of dashboards and one product name are the same as in an upstream rule file. No rule file has a copied text; 89 have inherited conditions, each with a reason
- Checks, Python 3.14 on Windows: only old CIS numbers, titles and names of arguments, and the rules added to `detailed` differ from the state before, and no outcome or level does; all 361 files are the same byte for byte after the move; the comparison of the rules (3,788 approved differences, 0 problems); the whole test suite in six processes (8,456 of 8,457 tests pass; the one about symbolic links cannot run on this laptop, a missing Windows right, the same before); and the ledger, boundary, inherited line, rule text and architecture gates. The comparison of rules takes the level from `default` now, so four approved levels show that it hid. The CI on GitHub did not run, because nothing is pushed yet

## Rollback

Revert the commits, the last one first.
