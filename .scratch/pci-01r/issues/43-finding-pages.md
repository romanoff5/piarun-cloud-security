# 43 — Viewer: findings and evidence

Status: done
Phase: PCI-07. Size: M. [41](41-viewer-shell.md) is done.
Approval: owner-authorized isolated development on `ticket-43`. Default selection and integration remain subject to acceptance.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

Implementation checkpoint: the opt-in preview passed targeted Windows validation and independent corrective review.

## Goal

Findings show status, evidence, reasons, remediation and exceptions completely.

## Scope

- Finding list and details, evidence cards, attack paths, exceptions, unknown and incomplete.

## Tests

- The four outcomes, an exception, a finding with many items, missing evidence.

## Acceptance

- No evidence that is visible today is lost.

## Rollback

Generate the report with the former renderer from the same results.

## Requirements for the isolated implementation

- Keep service finding-list and rule-item addresses, account and service context, list counts, and navigation to affected resources.
  Keep the existing severity choices and search. Status and severity have separate meanings. A finding can be incomplete while
  still showing confirmed flagged items, and historical zero counts cannot establish a secure result without evidence.
- Show the four item outcomes, checked and flagged totals, rule identity, assigned severity, disposition, exception scope and
  saved item keys or fingerprints. Keep applied exceptions separate from unknown items and from resolved findings.
- Preserve the rationale, remediation, compliance references, policy profile and threshold, assessment confidence and claim,
  verification and collection status, reason codes, required checks and their results, evidence sources, observed values and
  technical attributes. Keep account, owner, region and resource identifiers and the associations that make them actionable.
- Show the saved attack-path candidates and relationship data where available. Keep graph and collection limits visible and
  avoid taking an absent observation as proof that no relationship exists. Identify a relevant field from the saved evidence
  source or checked item path, even if the resource has no declaration or its values could not be loaded.
- Cover findings over more than one resource type. A declared resource can use its existing sections, with its path and
  associated finding evidence alongside it. Keep navigation through the existing bridge for the other types.
- The file and SQLite paths display the same saved evidence. Preserve separate states for missing, empty, unreadable, false
  and zero. Render untrusted values as text. Use safe report links, and load report data only from the saved file or loopback.
- Keep the independent viewer opt-in for the checkpoint. Validate synthetic schema 0 and 1 files, report-server responses,
  existing performance budgets and both themes. Compare visible evidence with the baseline in a browser. Owner approval of
  visible differences, Linux and full CI acceptance remain part of the switch decision.

## Coordination and provenance

- Develop from `85fd457a74587ee2791088510d68683a5951ff3b`. [The published resource interfaces](42-resource-renderer.md#interfaces-for-ticket-43)
  support finding-specific resource sections. They do not expose field marking or mixed-resource grouping. Show those
  annotations in the finding page and keep grouping in the finding code. No request for a shared renderer change is needed.
- The source-aware session specifies and compares the former behavior. The separate authoring session receives this contract,
  the approved design, and the published independent APIs. Any resemblance beyond documented interfaces is reviewed before integration.

## Integration checkpoint

- Use `piarun.report.finding_preview.write_finding_preview(files, old)` for a report that already has saved results,
  packaged former pages and their bridge. Generate a normal report to return to the default viewer. In the preview,
  **Open former finding view and exports** opens the same saved report and address through the former driver.
- Finding-specific grouping and field annotations use saved item paths, card or observation identity, and the published
  resource interfaces. An ambiguous resource stays unverified. For SQLite, open the normal resource page from an
  inline section when related context was left out of the scan summary.
- A complete inline SQLite panel would need a public context service reviewed with ticket 42. Proposed contract:
  `resourceContext(resource, declaration, {results, stored})` returns the report context for the declared sections
  plus the names of related parts that did not arrive. It would reuse the resource page's existing collection logic
  and preserve its failure rules. The checkpoint uses the full resource page link while that contract is unresolved.

### Visible differences for owner approval

| Area | Preview |
|---|---|
| Finding list | A table with separate status, severity and counts, and labeled search and filters. The finding title opens its detail page. |
| Evidence and affected resources | The detail page shows reasons and saved evidence, then groups checked items by resource type. A declared resource can open its sections from the item. |
| Incomplete and historical results | Visible incomplete or unverified status with known flagged items still identified. Saved exception rows remain associated with their paths and item keys. |
| Related resources and attack paths | Saved relationships and attack-path candidates show their recorded limits. Affected items keep paths, links and field names when details could not be read. |
| References and exports | Active references are HTTPS. Other references are shown as text. The former finding view and its exports are accessible from the detail page. |

### Validation and remaining acceptance

- On Windows with Python 3.14.4, pytest 9.0.3, Node 24.15.0 and Playwright 1.63.0, 64 targeted Python checks and
  50 finding, navigation and resource Node checks passed. These included the default viewer asset contract and the
  read-only SQLite HTTP contracts.
- `python -B tools/verify_finding_preview.py --sizes 300 1500 6000` passed. Three baseline findings exposed 54 distinct
  saved evidence values, all preserved by the preview in both themes. The synthetic mixed-resource finding, former
  view access, hostile values, and file and loopback SQLite reports passed in schemas 0 and 1. The declared S3 file
  panel showed its saved scan context. The SQLite preview linked to the full resource page for that context.
- Browser open, search and item-list measurements in seconds were 0.276/0.032/0.066 for 300 resources,
  0.209/0.027/0.088 for 1,500 and 0.245/0.032/0.231 for 6,000. The existing timing limits were used unchanged.
- The architecture ratchet, provenance ledger, import boundaries and inherited-lines checks passed. The measured
  inherited-line delta was zero from `85fd457a7`. The current packaging manifest includes all seven preview assets.
- A separate reviewer confirmed the corrected assessment and resource associations and the limited SQLite context.
  The pinned wheel, Linux and full CI gates, and owner acceptance of the visible differences and reference images
  remain required for a default switch. Ticket 42's remaining steps and the shared context decision are independent
  of the local preview. The default generation path still selects the former finding driver.

### Acceptance (2027-01-01)

The owner has accepted this ticket with the visible differences above (E-113).
### The pages are the default (2027-01-01)

The owner wants no former finding pages in a report any more (E-115). So:

- Every report has the new pages for `services.X.findings` and `services.X.findings.RULE.items`, for all providers. The preview with its own
  writer, the address `?finding_view=former` and the button for the former view are gone. This replaces the integration checkpoint above.
- **Files:** a finding has CSV and JSON, with the names of the former files. Each flagged item has a row with its path, its places and all fields of
  its resource. The former files left out items without a resource. A resource that could not be read says so in the column `Not read`.
- **List:** what needs attention comes first, with the number of findings shown.
- **Resource details** open in the item for every type, also with the context from the report server and for types without a declaration.
- The pages of the display filters (`services.X.filters.NAME.items`) and the types of Azure, Google Cloud and the others stay with the former driver.
- A former script still runs once after loading and wrote "0 of 0 shown" into the new list. The count has a class of its own now, with a check.

Checks: `tools/verify_old_pages.py` compares the counts of every list and every row of the files with the former pages, for synthetic AWS, Azure
and Google Cloud reports: 593 addresses without a problem. With a row, a field or a finding taken away on purpose, it reports 40, 40 and 7 problems.
`tools/verify_finding_pages.py` is part of the CI gate `report_frame` now.

Integrated into `main`. The 36 new reference images of six views come from CI run 53212647954. The owner approved them in advance, without looking at each one (E-116). The full CI passed on `d28ce0fd8` on Linux and Windows, with these images. Nothing of this ticket is open.
