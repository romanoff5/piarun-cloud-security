# 78 — Inherited lines only go down

Status: needs-triage
Phase: PCI-03. Size: S. Blocked by: [71](71-ratchet-checker.md).
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The roadmap promises that the number of inherited lines only falls after PCI-03. CI shows it. It is a progress indicator and no proof of independence.

## Scope

- Count, for every production file, the lines that also exist in the audited upstream revision, with the rules of `tools/pci_provenance.py`. New lines of a repair in an inherited file do not count.
- A committed number for each phase; higher fails, lower must be recorded, as in the ratchet.
- CI fetches the one upstream revision that is already part of the history of this repository, with depth 1. Nothing is loaded from upstream.
- Open question for triage: is a gate worth the additional fetch, or is a report at the end of each phase enough?

## Tests

- A restored inherited file, a renamed one, a deleted one, a repair with new lines, a missing revision.

## Acceptance

- The number equals the one of `PCI-01-METRICS.json` for the audited commit.
- The CI gets less than 15 seconds slower.

## Rollback

Revert the commit; nothing else depends on it.
