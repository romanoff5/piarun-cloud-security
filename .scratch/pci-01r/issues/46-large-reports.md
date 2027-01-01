# 46 — Large reports

Status: needs-triage
Phase: PCI-07. Size: M. Blocked by: [42](42-resource-renderer.md), [43](43-finding-pages.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Reports with 6,000 resources stay usable, and nothing is cut.

## Scope

- Paged lists, loading in parts, less repetition: evidence cards and observations are more than 80% of a results file today.

Not in scope: removal of evidence to save space.

## Tests

- The budgets of PCI-02 for 1,500 and 6,000 resources, in the browser too.

## Acceptance

- Search and counts always cover all items, not only the visible page.

## Rollback

Revert the commit; nothing else depends on it.

## Implementation requirements and acceptance matrix (2027-01-01)

- Establish baseline using [10](10-budgets-large-reports.md) and existing budget tooling. Measure 300, 1,500 and 6,000 synthetic resources; retain existing thresholds and three-run methodology. Characterise 15,000 and 30,000 resources separately as stress tests, not new mandatory timing thresholds. Record versions, runner, timings, file size and peak Python/browser memory (document measurement limitations).
- Use bounded DOM rendering, pagination or virtualisation and incremental loading. Keep deterministic ordering, stable identifiers, global search, combined filters, sorting and counts across all records; test first/last/empty pages, page changes, reset and rapid interactions. A single finding with thousands of affected resources must remain navigable.
- Reduce repeated evidence and observations only through lossless representation. Compare canonical resource, finding, observation, evidence and relationship inventories before/after; preserve original values, completeness flags and historical JSON/SQLite reading. No silent truncation, arbitrary caps, dropped evidence or relaxed budgets.
- Preserve export, comparison, historical reports and the independent report service contracts from [44](44-report-server.md) and [45](45-exports-history.md). Test those boundaries before acceptance; coordinate integration if either changes.
- Preserve D-17 regression coverage from [70](70-d17-large-report-does-not-open.md), visual gates, offline browser operation, loopback/origin protections and escaping of hostile evidence. Test malformed references, missing data and explicit incomplete collection. No external CDN, network or credential access.
- Record before/after measurements and canonical equivalence, browser results and existing architecture/security gates. Do not mark done until 42/43 are accepted and required checks pass. Roll back by reverting the implementation without invalidating existing reports.

## Independence and downstream handoff

Use independent report boundaries; no new inherited runtime, assets or compatibility distribution. Deliver stable report contracts and synthetic fixtures to [47](47-scan-application.md) and [48](48-two-distributions.md). Record temporary migration dependencies and their retirement owners for PCI-11; preserve historical data through independent readers. Supply artifact/report inventory and provenance evidence to PCI-12 zero-upstream-reference verification; retain mandatory notices and do not rewrite history.
