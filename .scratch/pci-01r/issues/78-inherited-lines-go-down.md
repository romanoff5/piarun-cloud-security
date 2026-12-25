# 78 — Inherited lines only go down

Status: done
Phase: PCI-03. Size: S. Blocked by: [71](71-ratchet-checker.md).
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The roadmap promises that the number of inherited lines only falls after PCI-03. CI shows it. It is a progress indicator and no proof of independence.

## Scope

- Count, for every production file, the lines that also exist in the audited upstream revision, with the rules of `tools/pci_provenance.py`. New lines of a repair in an inherited file do not count.
- A committed number for each phase; higher fails, lower must be recorded, as in the ratchet.
- CI fetches the one upstream revision that is already part of the history of this repository, with depth 1. Nothing is loaded from upstream.
- It is a gate and not only a report: the [target architecture](../../../docs/pci/PCI-01/PCI-01-TARGET-ARCHITECTURE.md) that the owner approved says so (E-33).

## Tests

- A restored inherited file, a renamed one, a deleted one, a repair with new lines, a missing revision.

## Acceptance

- The number equals the one of `PCI-01-METRICS.json` for the audited commit.
- The CI gets less than 15 seconds slower.

## Rollback

Revert the commit; nothing else depends on it.

## Comments

2026-12-25: `tools/pci_inherited_lines.py` with `tools/ratchet/inherited.py`; numbers in `tools/ratchet/inherited_lines.json`.

- The count gives 58,107 for the audited commit, as `PCI-01-METRICS.json`. The moved Git functions (`tools/pci_git.py`) reproduce inventory and metrics byte for byte.
- A full count takes 20 to 45 seconds. A file's number depends on this file and on upstream only, so CI counts just the files that changed. The first run after this commit counts everything once.
- Tests may not start Git. So the scenarios of this ticket were tried in throwaway clones, also a shallow one as in CI; `tests/test_pci_inherited_lines.py` tests the decisions.
- The 20 commits that changed the product since the audit were replayed: none would have failed by mistake.
- The GPL text that the report shows (236 lines) is now third-party text, because the Free Software Foundation wrote it.
- Limit: a repair that repeats a line of an inherited file can raise the number by this line.

2026-12-25, verification asked for by the owner. Three statements above were wrong or incomplete:

- "A file's number depends on this file and on upstream only" was not true for `b619e6ff8`. With `-C` given twice, Git looks for copied lines only in files that also changed, so a
  number could depend on other files. With `-C` three times it is true. No number changed: all 1,824 files of the audited commit have the count of the published inventory.
- The GPL text did not exist in the audited commit. It was added afterwards by `938aea89f`. It explains nothing of the difference between the audit and today.
- A change of the counting rules could lower the numbers without a word. Now it needs a named adjustment.

The record, its rules and the evidence are described in [architecture-ratchet.md](../../../docs/architecture-ratchet.md#inherited-lines).
