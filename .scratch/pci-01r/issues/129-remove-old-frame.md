# 129 — Remove the old frame of the report

Status: needs-triage
Phase: [PCI-11](../../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-11-legacy-retirement---effort-m), moved from PCI-07 (E-120). It was step 9 of [ticket 41](41-viewer-shell.md). Size: S. Blocked by: the start of PCI-11.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The repository and the package have one frame of the report. Every scan writes the new one since 2027-01-01.

## Decision of the owner (2027-01-02)

The old frame goes with the rest of the inherited code in PCI-11, together with step 10 of [ticket 42](42-resource-renderer.md) (E-120). Until then it stays, unused, as the way back.

## Scope

- The code that only the old frame needs, and the switch `NEW_FRAME` in `ScoutSuite/bridge/report_page.py`.
- What the old pages of resources and findings still need stays, until tickets 42 and 43 replace them.
- `tools/verify_old_pages.py` compares both frames. Before the old one goes, it gets expected values of its own.
- Whoever does this reads inherited report code, so it is not a session that writes the new viewer.

## Tests

The gates of ticket 41, and the 102 reference images are equal. The package has no file that nothing uses.

## Acceptance

Inherited lines fall, no visible difference, and reports that were written before still open.

## Rollback

Revert the commit.
