# 82 — Mapping between the model and results schema 1

Status: ready-for-agent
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
