# 01 — Minimum provenance governance

Status: ready-for-agent
Phase: PCI-02. Size: S. Blocked by: approval of the roadmap.
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

New tests and later code have a record of their sources from the first file on.

## Scope

- A ledger, one file for each component, with the fields of the independence standard: sources, design decisions, author or tool, reviewer, date, commit, exposure to inherited code.
- Rules for sources: allowed, not allowed, and formats only from observed files.
- A rule for AI tools: record tool, input and whether the session had read inherited code.
- A place and a marker for independent tests, so that they are never mixed with inherited ones.
- All audit tools use the exclusion check of `tools/pci_provenance.py`.

## Tests

- A small check that every file in the independent test folder has a ledger entry. It fails on a deliberate gap.

## Acceptance

- A reviewer can answer for a sample test: from which source, by whom, seen what.
- No contract, schema or CI ratchet is defined here; that is PCI-03.

## Rollback

Revert the commit; nothing else depends on it.
