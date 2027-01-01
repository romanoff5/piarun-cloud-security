# Design system of the report

The HTML report of Piarun Cloud Security uses the same design language as Piarun Security Report. This file records where each
value comes from, how the parts correspond, and where the two differ on purpose.

| | Repository | Commit |
|---|---|---|
| Reference | `romanoff5/security_report` (private, read only) | `6717634acadb18491e0cae9c70733fe216a109e2` |
| Baseline of this work | `romanoff5/piarun-cloud-security` | `a216892c6558f7c8169c207728db93d3b4487f22` |

Values were read from the reference's stylesheets (`backend/security_reports/static/security_reports/css/`) and compared with computed
styles of its running interface.

## Where things are

Our own files are in `piarun/report/viewer/` ([ticket 127](../../.scratch/pci-01r/issues/127-own-viewer-files.md)). Those marked with * are still in
`ScoutSuite/output/data/inc-scoutsuite/`. A report has all of them in its folder `inc-scoutsuite`.

| File | Content |
|---|---|
| `css/tokens.css` | Every colour, size, radius and shadow. Colours are `light-dark()` pairs |
| `css/scoutsuite-dark.css`, `css/scoutsuite-light.css` | Only choose the scheme. The theme switch swaps them |
| `css/icons.css` | Product mark and line icons, as data URIs |
| `css/components.css`, `css/modal.css` | Buttons, fields, badges, tables, menus, dialogs |
| `css/shell.css` | Sidebar, page header, footer |
| `css/dashboard.css` | Status labels, numbers, table of services |
| `css/findings.css`, `css/finding_pages.css`, `css/history.css` | Findings list, details and evidence; local scan history |
| `css/resources.css` | Resource pages that `piarun` draws: lists, sections, notes such as "Not read" |
| `css/print.css` | Print |
| `css/finding-status.css` * | Icons and colours of findings |
| `css/scoutsuite.css` * | Entry file of today's page: only imports the files above and the next one |
| `css/old-pages.css` * | The rest of the findings, resources and print styles. Also in the new frame, after all its styles |
| `js/navigation.js` | Sidebar disclosure, current page, breadcrumb |
| `js/scan_history.js` | Local scan history |
| `js/declarations.js`, `js/resource_*.js` | Resource pages from a declaration ([ticket 42](../../.scratch/pci-01r/issues/42-resource-renderer.md)). The declarations are in `piarun/report/resource_types/` |
| `old_frame.js` * | Skip link, settings, dialog name and focus |

Rules for changes:

- What the viewer says about a value ("Not read", "None", "Not in the results") never looks like a value: italic and muted, and "Not read" has a dashed border.
- Use a token, not a literal colour. A new colour needs both values of the pair.
- `location.hash` is the router of the report, so an ordinary `#anchor` link opens a wrong page.
- Icons stay data URIs. Browsers refuse mask files on `file://`, the sanitizer removes inline `<svg>`, and the package ships no images.
- Do not use ids that contain `navbar`, `.list` or `.details` for new elements. The page logic shows and hides elements by these patterns.

The report needs a browser with `light-dark()` and `:has()`: Chrome or Edge 123, Firefox 121, Safari 17.5, or later. The reference has the
same requirement.

## Token catalogue

The 37 tokens that have the reference's names have exactly its values. The rest name values that the reference writes inline.

| Token | Light | Dark | Source |
|---|---|---|---|
| `--bg` | `#f4f6f3` | `#171c20` | `00_variables_base.css` |
| `--panel` | `#ffffff` | `#22282e` | `00_variables_base.css` |
| `--line` | `#dde4da` | `#414d56` | `00_variables_base.css` |
| `--row-line` | `#edf1f4` | `#414d56` | `05_tables_base.css` `th, td` |
| `--text` | `#343A40` | `#e4e9ed` | `00_variables_base.css` |
| `--muted` | `#59656f` | `#aebac4` | `00_variables_base.css` |
| `--slate` | `#495057` | `#b9c5cf` | `00_variables_base.css` |
| `--table-head` | `#edf1ec` | `#2b333b` | `00_variables_base.css` |
| `--row-hover` | `#fbfcfd` | `#293138` | `05_tables_base.css` `tr:hover td` |
| `--code-bg` | `#f4f6f8` | `#1b2228` | `00_variables_base.css` |
| `--selected-bg` | `#e9f2da` | `#303f30` | `00_variables_base.css` |
| `--lime` | `#94D82D` | same | `00_variables_base.css` |
| `--blue` | `#487513` | `#94d82d` | `00_variables_base.css` |
| `--green` | `#396b20` | `#a8db73` | `00_variables_base.css` |
| `--amber` | `#805600` | `#f0c66f` | `00_variables_base.css` |
| `--orange` | `#a04418` | `#ffb38b` | `00_variables_base.css` |
| `--red` | `#a52e32` | `#ffaaa7` | `00_variables_base.css` |
| `--control-border` | `#6b7783` | `#768898` | `00_variables_base.css` |
| `--control-hover` | `#f2f6ec` | `#293138` | `00_variables_base.css` |
| `--focus-ring` | `var(--blue)` | same | `00_variables_base.css` |
| `--primary-bg` | `#f5f8f2` | `#1a2417` | `00_variables_base.css` |
| `--primary-hover` | `#e8f1df` | `#25371b` | `00_variables_base.css` |
| `--primary-text` | `#365b20` | `#8ce619` | `00_variables_base.css` |
| `--primary-border` | `#487513` | `#8ce619` | `00_variables_base.css` |
| `--selection-accent` | `#94d82d` | same | `00_variables_base.css` |
| `--disabled-bg` | `#e9ece8` | `#30383f` | `00_variables_base.css` |
| `--disabled-text` | `#626b70` | `#a0aab3` | `00_variables_base.css` |
| `--severity-critical-bg` | `#fdecec` | `#3b2529` | `00_variables_base.css` |
| `--severity-critical-line` | `#f4c7c7` | `#734449` | `05_tables_base.css` `.Critical` |
| `--severity-medium-bg` | `#fff6df` | `#3c3524` | `00_variables_base.css` |
| `--severity-medium-line` | `#ecd187` | `#75603b` | `05_tables_base.css` `.Medium` |
| `--severity-low-bg` | `#ebf7ee` | `#26372a` | `00_variables_base.css` |
| `--severity-low-line` | `#b9dfc1` | `#4c6347` | `05_tables_base.css` `.Low` |
| `--severity-info-bg` | `#edf3f7` | `#29343e` | `00_variables_base.css` |
| `--severity-info-line` | `#cfdce4` | `#435d72` | `05_tables_base.css` `.Informational` |
| `--status-bg` | `#f3f6f8` | `#293138` | `05_tables_base.css` `.status` |
| `--status-line` | `#dce5eb` | `#435d72` | `05_tables_base.css` `.status` |
| `--sidebar-bg` | `#20252a` | same | `00_variables_base.css` |
| `--sidebar-hover` | `#2b3137` | same | `00_variables_base.css` |
| `--sidebar-line` | `#171b1f` | same | `01_layout_shell.css` `.sidebar` |
| `--sidebar-text` | `#a8b0b7` | same | `01_layout_shell.css` `.nav` |
| `--sidebar-active-bg` | `rgba(148, 216, 45, .14)` | same | `01_layout_shell.css` `.nav.active` |
| `--sidebar-width` | `220px` | same | `01_layout_shell.css` `.sidebar` |
| `--font` | `Inter, "Segoe UI", Arial, sans-serif` | same | `00_variables_base.css` `body` |
| `--font-mono` | `Consolas, ui-monospace, monospace` | same | `16_finding_read_page.css` `code` |
| `--content-max` | `clamp(2400px, 85vw, 3400px)` | same | `00_variables_base.css` |
| `--radius` | `7px` | same | `00_variables_base.css` |
| `--radius-control` | `5px` | same | `04_forms_controls.css` `button` |
| `--radius-badge` | `4px` | same | `05_tables_base.css` `.badge` |
| `--control-height` | `32px` | same | `00_variables_base.css` |
| `--control-height-sm` | `28px` | same | `00_variables_base.css` |
| `--control-font` | `13px` | same | `00_variables_base.css` |
| `--table-font` | `13px` | same | `00_variables_base.css` |
| `--shadow-panel` | `0 1px 2px rgba(20, 35, 50, .04)` | same | `00_variables_base.css` `.panel` |
| `--shadow-menu` | `0 8px 24px rgba(20, 35, 50, .12)` | same | `07a_row_action_popover.css` |
| `--shadow-dialog` | `0 22px 60px rgba(20, 35, 50, .25)` | same | `04a_modal_shell.css` `.modal` |

Type sizes follow the reference: page title 22px/600, section 18px and 15px, body 14px, controls and tables 13px, badges 11px, table
headers 11px/700 in capitals with .04em spacing, eyebrow 12px. The font stack is `Inter, Segoe UI, Arial`. The reference ships no web font,
so none is bundled here.

Not taken, because nothing here uses them: `--on-accent`, `--danger-bg`, `--danger-hover`, `--severity-high-bg`, `--dark`, `--ink`,
`--table-font-sm`, `--remediation-*`.

## Parity matrix

Checked by eye against the running reference at 1440 and 390 pixels, and by computed values. Evidence is in [screenshots](screenshots): the old
report on the left, the new one on the right, from the same synthetic scan.

| Reference | Here | Difference | Evidence | Result |
|---|---|---|---|---|
| `.sidebar`, `.brand`, `.nav` | `#metadata.list` | Two more levels, because a report has services and resource types | dashboard | PASS |
| `.topbar`, `.eyebrow`, `h1` | `.topbar` | The eyebrow is the account on the dashboard and a breadcrumb elsewhere | all | PASS |
| `.metric-grid`, `.metric` | Dashboard cards | Cards are not links. They add up the columns of the table | dashboard | PASS |
| `.table-panel`, `th`, `td` | Results by service, history, dialogs | Row padding 8px 10px, the reference's base density | dashboard | PASS |
| `.badge`, `.Critical`, `.Medium`, `.Low`, `.Informational`, `.status` | Danger, Warning, Good, Review, other states | The words of the scanner are kept. Dashed border: no verified result | finding-details | PASS |
| `.list-controls`, `.tab.active-filter`, `.list-summary` | Finding filters | Lists for status and severity in place of tabs, with a search and the number shown (E-115) | findings | PASS |
| `.finding-quick-modal` | Finding details | A page of its own, not a dialog, to keep links and page state (E-115) | finding-details | PASS |
| `.panel` | Resource list and resource details | None | resource | PASS |
| `button`, `input`, `select`, `:focus-visible` | The same | None | finding-details | PASS |
| `.row-action-popover` | Filters and Settings menus | Opens beside the sidebar | design gate | PASS |
| `.modal`, `.modal-header`, `.icon-button` | Dialogs | Bootstrap's behaviour. No moving or resizing | design gate | PASS |
| 900px layout | Top bar with a menu button | A button instead of a row of icons, because there are up to ten groups with nested links | findings-390 | PASS |

## Deliberate differences

- **Icons.** The line icons were drawn for this report in the reference's style. The reference has no icons for most cloud service groups.
- **Warning icon.** It is now a triangle. Danger and Warning had the same icon and differed by colour only.
- **Status words.** Each finding shows its status as a word. The classification is the existing one.
- **Not in use** is neutral, not green, so that it does not look like a passed check.
- **Skip link.** The reference has none. The navigation here is much longer.
- **Print** always uses the light colours.

Defects of the old report that the redesign removed: unreadable evidence cards in the dark theme, no navigation or settings below 768 pixels,
a dead "Display account ID on all pages" control (now in Settings), download buttons that ignored a click on their icon, a settings menu that
stayed open behind a dialog, a broken image in the footer, and a cut-off print page.

## Checks

`tools/verify_report_design.py` runs inside the browser gate `tools/verify_report_e2e.py`. It measures contrast in both themes, control names
and target sizes, overflow at 1440, 1280, 1024, 768, 720 (1440 at 200% zoom) and 390 pixels, print, and the keyboard paths. It is not a full
WCAG audit, and nobody has tried the report with a screen reader. `tools/capture_report_screens.py` makes comparable screenshots.

`tools/verify_report_frame.py` checks the frame of `piarun` with small pages in place of those for resources and findings, until ticket 41 switches the report to it.
`tools/verify_old_pages.py` opens the pages for resources and findings of synthetic AWS, Azure and Google Cloud reports in both frames, from files and from the report server,
and compares the texts and the saved files. `tools/old_page_differences.py` lists the visible differences that a resource page with a declaration may have. Both go with the former frame.
For findings, `tools/finding_page_differences.py` compares the counts of the lists and the rows of the files instead of the text. `tools/verify_finding_pages.py` checks the pages for findings themselves.
`tools/verify_page_fields.py` compares every AWS page with the former one: each field, and the words in their order. It also puts values of a wrong form and hostile texts into each field. `tools/page_words.py` names what a page may leave out.
`tools/verify_resource_pages.py` checks missing and unread values, addresses, both themes at six widths, and that every page is the same from the report server.
`tools/verify_resource_files.py` compares their CSV and JSON files with those of the former pages. `tools/verify_large_pages.py` goes
through lists with 2,500 entries, which have pages of 100 (`pager.js`).
The checks find the frame by role, name and text ([`tools/report_frame.py`](../../tools/report_frame.py)), not by ids or classes, so they judge any frame that looks and
works the same.

The CI also compares 17 views with approved images. [Reference images](REFERENCE_IMAGES.md) says how, and how to approve a change.

## Assets and licences

| Asset | Origin | Licence |
|---|---|---|
| Product mark in `icons.css`, `favicon.ico` | Security Report, by the owner of both projects | Used with the owner's permission for this product |
| Line icons in `icons.css` | Drawn for this report | GPL v2, as this repository |
| Status icons | Font Awesome Free, already bundled | See [NOTICE.md](../../NOTICE.md) |

The favicon of NCC Group was replaced. The attribution to the original
project stays in the footer, in the About dialog and in NOTICE.md.
Captures of the reference are not stored here, because that repository is private.

## Limits

- The checks use synthetic AWS data. The Azure, GCP and other templates compile and share these styles, but their pages were not reviewed one by one.
- Bootstrap and its two theme files are still loaded underneath. Removing them is separate work.
- A shared token package for both products would avoid copying `tokens.css`. It needs a decision by the owner.
