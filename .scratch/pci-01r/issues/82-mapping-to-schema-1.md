# 82 — Mapping between the model and results schema 1

Status: done
Phase: PCI-03. Size: M. Blocked by: [80](80-typed-model.md).
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

What `piarun` produces can be read by everything that reads reports today, and today's reports can be read by `piarun`.

## Scope

- `piarun.contracts`: results of schema 1 to the model and back, for the JavaScript and the SQLite format.
- Fields that the model does not know are carried along unchanged and in their place.
- Written by a session that has not read inherited code, from [EXTERNAL-CONTRACTS.md](../../../docs/pci/EXTERNAL-CONTRACTS.md) and from files that synthetic scans produce.
- Values from a file are untrusted: limits for size and depth, no code is run, a wrong type is an error that names the field.
- Not in scope: schema 0 (`piarun.legacy`), writing of the HTML page.

## Tests

- There and back without a difference, by the canonical comparison of `tests/contract/`: every synthetic account, careful, bad and refused; with exceptions; after `--update`.
- Unknown fields on every level survive. Another schema version is refused.
- Hostile files: wrong types, deep nesting, a database that is none, names with dots, slashes and control characters.
- A finding that has no flagged item but missing data stays incomplete in both directions.

## Acceptance

- No difference in any account. Every field of the contract is used by a test.
- The ledger entry names no inherited source.

## Rollback

Revert the commit; nothing else depends on it.

## Comments

2026-12-25: Implemented in commit `2e8f55f99`. The full CI passed on `3bc13c1c3` (run 51838572759, Linux and Windows, 4,001 tests each).

- 25 reports go there and back in both formats without a difference, also by a comparison of all fields and types: 21 AWS accounts, Azure, Google Cloud, with exceptions, after `--update`.
- The document is computed from the model, and only the difference to the file is carried. So a test can demand that the model explains the file. This showed two mistakes that the round trip alone had
  hidden: "not applicable" became "secure", and a scan of selected services counted as complete.
- In 1,021 findings of 28 observed files, today's reports contradict the model in few fields: counts of evidence policies, which count objects and not evaluations (88), paths of observations (21), a
  status that is missing although nothing was checked or another rule left a gap (7), and `checked_items` without its unknown item (3). The words of the file are written back.
- Ten mistakes were put into a copy of the mapping by hand. The tests noticed each.
- 100,000 small resources (17 MiB): 4.8 s to read, 1.2 s to write; 191 MiB of memory at most.
- Limits: settings that belong to a service or Region and not to a resource, such as the password policy, are carried and not yet part of the inventory. Schema 1 has no word for an absent value; it is
  written as null. Secure items are only counted, as today.
