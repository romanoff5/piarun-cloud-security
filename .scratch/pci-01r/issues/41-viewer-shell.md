# 41 — Viewer: frame, navigation, dashboard

Status: done
Phase: PCI-07. Size: L. Blocked by: nothing for steps 1 and 3 to 6. Tickets [39](39-visual-regression-gate.md), [40](40-results-writer.md) and [73](73-ratchet-javascript.md) are done.
Approval: owner, 2027-01-01: all recommendations A to I are accepted (E-104). The switch (step 8) and the removal (step 9) follow decision F.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

An independent frame follows the present design system.

## Scope

- Sidebar, header, dashboard, themes, menus, dialogs, search, history.
- No inherited script or template. Decide whether jQuery, Handlebars and Bootstrap are still needed.

- A session that has not read `ScoutSuite/output/html.py` writes it. The session of [ticket 40](40-results-writer.md) has.

## What the writer knows (2027-01-01)

The requirement below comes from the approved images, the [design system](../../../docs/design/DESIGN_SYSTEM.md), the synthetic results file, our own test tools, and the report of the appearance gate in a
browser: its accessibility tree, addresses, focus and downloads. The source of the page was not opened.

- **One slip.** A search for the names of files that use the report ran over the whole folder, so it went through `ScoutSuite/output/html.py` and copies of it in `.claude/worktrees`. It printed names of files only, no line of them.
- The browser printed error messages of today's scripts on its console. Two names of functions were in them.
- Names of files, ids and classes of today's report are known from the design system, the [inventory](../../../docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv) and our test tools.

The ledger entry says the same as its `exposure`: `observed-output`.

## Requirement

### Page

| Part | Observed |
|---|---|
| Files | `NAME.html`, with folders beside it and the data in `scoutsuite-results/`. Opens from `file://` and from the loopback server. No other request |
| Address | The part after `#` names the page. None: dashboard. `services.SERVICE.findings`: findings of a service. `services.SERVICE.findings.RULE.items`: resources of a finding. Any other: the `path` of a resource type or summary from `metadata`. An address can be opened directly, reloaded and saved as a bookmark |
| Order of the keyboard | First the link "Skip to content", which moves the focus to the title and leaves the address alone. Then sidebar, header, content |
| Footer | Product, "Based on Scout Suite, copyright NCC Group and contributors, GNU GPL version 2", links to the license and the notices. **Legally required; the text stays** |

### Sidebar

- Product mark, "Dashboard", then the groups of `metadata` in alphabetical order, each with its icon. At the bottom "Filters" and "Settings".
- A group opens its services; a service opens "Dashboard", its summaries, the heading "SERVICE CONFIG" and its resource types with the number of resources. A type without a number was not read in this scan.
  Types with `hidden` are left out. Groups with summaries have the entry "Summaries".
- Groups open independently. The group, service and entry of the open page are open and marked, also for screen readers.
- Up to 900 pixels wide it is a bar at the top with the buttons Filters, Settings and "Services". Choosing a page closes the list.

### Header

- Dashboard: "PROVIDER › ACCOUNT" and the title. Other pages: the path "Dashboard / SERVICE" and the title. With "Account ID on all pages" both lines are there.
- At the right "Scans & Snapshots"; on pages with resources also "CSV" and "JSON".

### Dashboard

- Five cards, each the sum of its column: Services, Resources, Rules, Findings, Checks.
- A table with one row for each entry of `last_run.summary`, sorted by its key. Columns: `resources_count`, `rules_count`, `flagged_items`, `checked_items`, status. The name links to the findings.

| `status` | Word | Icon and colour |
|---|---|---|
| `issues` | Issues found | By `max_level`: danger or warning |
| `issues` with incomplete rules or collection issues | Issues found (incomplete) | The same |
| `incomplete` | Incomplete | Question mark, dashed border |
| `not_in_use` | Not in use | Neutral, dashed border |
| `passed` | Passed | Check mark, green |

The sample has no other. `not_assessed`, for a service that was skipped, exists too; its word is observed before step 5. Any unknown value is shown as it is, marked as not verified, and **never as passed**.

### Menus, themes and dialogs

| Part | Observed |
|---|---|
| Filters | The filters of the open page, or "No filters for this page" |
| Settings | Execution Details, Resources Details, Export Exceptions, Export Summary, About; the switches "Dark theme" and "Account ID on all pages" |
| Menus | Arrow keys move, Escape closes and gives the focus back, a dialog closes the menu |
| Theme | Dark at first, also if the system is light. The choice is kept in `localStorage` as `dark_theme_enabled`. Print is always light, without sidebar and buttons |
| Dialogs | Have a name, take the focus, keep it, and give it back. Closed by Escape, by the button and by a click beside them |
| Execution Details | Provider, time, services, version, ruleset with its text; the table of coverage with its three kinds of extra rows: denied actions, gaps of a collector, collection issues |
| Resources Details | Service, resource type, number; only types with resources. Button "CSV" |
| About | Product, source, attribution and license. **Legally required** |

### Files that a reader can save

| Action | File | Content |
|---|---|---|
| Export Exceptions | `exceptions-NAME.json` | The form that `--exceptions` reads, with the first line `exceptions =` |
| Export Summary | `summary.csv` | Service, Description, Affected resources, Risk level |
| Resources Details, CSV | `findings_summary.csv` | Service, Resource, # |
| CSV and JSON of a page | `id.csv`, `id.json` | The resources of the page. Belongs to [42](42-resource-renderer.md) and [43](43-finding-pages.md) |

### History

"Scans & Snapshots" opens a panel above the content: choose local files, compare two versions, clear. Limits: 24 versions, 64 MiB for each file, nothing is stored or sent. The script for it is ours.

### Security

Names, tags and texts in the results can come from an attacker who can name a resource in the scanned account. If one of them became markup, it could run code in the report and read all of it. So:

- The frame makes elements and sets text. It never turns a value into markup, and a gate refuses `innerHTML`, `insertAdjacentHTML`, `document.write`, `eval` and `new Function` in the new files.
- An address becomes a link only if it starts with `https:`, or is one of the report's own.
- CSV: a value that a spreadsheet would take as a formula is written as text. What today's export does is observed first.

## Weak points of today

| | Observed | Proposal |
|---|---|---|
| W1 | After "Back" to the dashboard, "Forward" does nothing | Repair |
| W2 | An address of a service that was not read, for example "EC2 Images", and one that does not exist, give an empty page with a title. Nothing says that the data was not collected | Repair: say "not read in this scan" or "this page does not exist". An empty page looks like "nothing there" |
| W3 | The CSV of Resources Details has five rows where the dialog has eight: regions are missing, and "Dns Domains" is called `dns` | Repair: the same rows as the dialog |
| W4 | Every page has the same title in the tab of the browser | Repair: name of the page before the product |
| W5 | The head of two tables in dialogs differs from the design system: light grey in the dark theme, black in the light one | Leave. It is approved, and a change is cosmetic |
| W6 | The switch for the account ID is forgotten on reload, the theme is not | Leave |

None of W1 to W4 is in an image.

## Decisions for the owner

All accepted on 2027-01-01 (E-104).

| | Question | Recommendation | Why |
|---|---|---|---|
| A | Are jQuery, Handlebars and Bootstrap still needed? | **Not for the frame.** They stay for the old pages only, and leave with them | The report already needs browsers of 2024. Those have dialogs and templates of their own, and a menu needs few lines. No new dependency takes their place. Font Awesome stays for the five status icons, because other drawings would be a visible change |
| B | Where do the new files live, and how do they get into the package? | `piarun/report/viewer/`, copied into the folder `inc-piarun/` beside `NAME.html`. `MANIFEST.in` gets the endings; the wheel has them already. Plain scripts, one global name, no build step | Chrome does not load JavaScript modules from `file://` (tried on 2027-01-01), and a bundler would be a new tool. Each file has a block of its own, so nothing leaks and no function has to be longer than 50 lines |
| C | How do the old pages work in the new frame? | **A bridge, in the same page.** The frame owns the address, title, menus and dialogs. It asks "show this page in this element" through a [small contract](#contract-for-the-old-pages). The bridge lives in `ScoutSuite/` | The results are loaded once, and the 102 images can stay equal. Not chosen: the old report in an `iframe`, which loads 30 MB twice and breaks print; or waiting until 42 and 43 are done, which is one big switch, and the other providers need the old pages until PCI-10D anyway |
| D | Who writes the bridge? | **Another session, which may read the old scripts.** It writes no part of the frame | I may not read them. The same separation as with the rules (E-68) |
| E | What happens with our own styles and scripts in the forbidden folder? | The session of D checks and **moves** them: `tokens`, `icons`, `components`, `shell`, both themes, `navigation.js`, `report_sanitizer.js`, `scan_history.js`. From `modal.css` and `scoutsuite.css` it takes out the inherited lines (3 and 7 when they were counted). After that I may read them at the new place | E-47: own code is not written twice. The inventory asks for a check before reuse |
| F | How to switch back? | **The switch is one commit, and reverting it is the way back.** The old frame stays, unused, until you agree to its removal, at the latest with ticket 43. No option on the command line | As in ticket 40. An option would be a promise to users. Installed versions stand side by side, so a user can go back at once |
| G | "Search" is in this ticket, but the frame has none. Only the list of findings has a search | **Moves to ticket 43,** with the list. The same for the content of "Filters" and for "CSV" and "JSON": the frame has their places, the pages fill them | A search over the whole report would be a new feature, and those are frozen |
| H | May W1 to W4 be repaired here? | **Yes, all four.** W5 and W6 stay | W2 and W3 hide missing data. W1 and W4 come almost for free with the new frame |
| I | The checks find elements by ids of the old page. May they look for what a user sees instead, such as the button "Settings"? | **Yes, as the first step, and proved on today's report.** No expectation changes | Then the same checks judge the old and the new frame, and the new one has no old ids |

### Contract for the old pages

| From | To | Meaning |
|---|---|---|
| Frame | Bridge | Is there a page for this address? |
| Frame | Bridge | Show it in this empty element. The answer comes when it is drawn: title, service, whether it can be saved, its filters |
| Frame | Bridge | Leave it. Save it as CSV or JSON |
| Bridge | Frame | Open a dialog with this name and this element |
| Bridge | Python | Styles, scripts and a piece of HTML that the page needs for the bridge. The frame puts them in and does not look at them |

Only the frame changes the address or listens to it. A page that fails is shown as an error with its address, never as empty. Tests of the frame use a bridge of their own with two small pages.

## Steps

Each is one commit that can be reverted alone. Nobody sees a difference before step 8.

| | Step | Session | Proof |
|---|---|---|---|
| 1 | Checks look for what a user sees (decision I) | This one | The gates pass on today's report; the 102 images are equal |
| 2 | Own styles and scripts are checked and moved (E) | The other one, [ticket 127](127-own-viewer-files.md) | Images are equal; inherited lines do not rise; ledger |
| 3 | `piarun.report` writes `NAME.html` and its folder, all or nothing; packaging | This one | Hostile names, a failure at each step, the installed wheel |
| 4 | Data and address; sidebar, header, footer, narrow screens | This one | Keyboard, W1, W2, W4, a server and `file://` |
| 5 | Dashboard, themes, menus, print | This one | Each status, an unknown one, sums, contrast |
| 6 | Dialogs and saved files | This one | Focus, W3, formulas in CSV |
| 7 | The bridge (C, D); history in the new frame | The other one, [ticket 128](128-bridge-for-old-pages.md); history this one | The old pages in the new frame, hostile values, SQLite |
| 8 | **The switch**, for all providers | This one | All gates below, in the CI before the merge, on the branch `ticket-41` |
| 9 | Removal of the old frame, after your word | Its own ticket, [129](129-remove-old-frame.md) | Inherited lines fall |

Functions without a page are tested with the test runner that Node brings along; Node is already needed by the gate for templates.

**Observed before steps 4 and 5:** how today's report shows results from SQLite, and each status. The new frame asks the server only for what
`tools/verify_sqlite_http.py` proves: `summary`, `data`, `page`, `full`.

## Progress

- **Step 1, done 2027-01-01.** The checks find the frame by role, name and text, in `tools/report_frame.py`. All of them pass on today's report, and 68 photographs are the same with the former and the new way. The 102 reference images wait for the CI.
- **Step 3, done 2027-01-01.** `piarun/report/page.py` with an empty page. No scan uses it.
- **Steps 4 to 6, done 2027-01-01,** in one commit, because the parts are only useful together. Also the history panel, which step 7 has in the table. No scan uses the frame yet.
  - **Checks:** `tools/verify_report_frame.py`, with small pages in place of the old ones: Back and Forward (W1), pages without content (W2), dialog and file with the same rows (W3), titles (W4), the contract for the old pages, both themes at six widths, print, keyboard and focus, hostile values in each text, a damaged file, `file://` and a report server. The CI runs it after the end-to-end check. Nine faults that were planted are each found.
  - **Images:** dashboard, both menus, history and three dialogs, in both themes at 1440 and 390 pixels, against today's report. Equal but for edges of single letters, and for the dialog Resources Details, which is 2 pixels higher.
  - **The results of a report server:** it answers `summary` with the same data but without the lists of resources. The frame needs no more than that.
  - **Different from today, for your approval before step 8:** today's report shows a service with an unknown status, or with none, in green and without a word, and "Passed" also if there are gaps. The new frame writes "Not verified", or the unknown word with "(not verified)", and "Incomplete". A resource type that was not read has "not read" in the sidebar and not "0". A value in a CSV file that starts like a formula gets a leading `'`, as in `report-tools`.
  - **The contract for the old pages** is in `piarun/report/viewer/js/pages.js`, for [ticket 128](128-bridge-for-old-pages.md): a script that is read before those of the viewer fills `Piarun.pages`.
  - **Display filters,** found by the session of ticket 128: `#services.SERVICE.filters.NAME.items` is an address too. It has the description as title, and the page comes from the old pages.
- **Step 7, done 2027-01-01:** [ticket 128](128-bridge-for-old-pages.md), by the other session.
- **Step 8, done 2027-01-01,** on `main` as `395cf4857`, after the same commit passed the CI on the branch. It is one line, `NEW_FRAME` in `ScoutSuite/bridge/report_page.py`, and the tests that go with it. The differences are approved (E-105).
  - **Passed on Windows with the switch on:** end to end, design, the frame, the old pages (593 addresses), the report server, the P5 pipeline, budgets for 300 resources, hostile content without its browser part, which needs Linux, and every test file that reads a report.
  - **Found by the P5 pipeline and repaired:** two analysis pages of IAM are in no list, and the frame said that they do not exist. It now asks the old pages for each path of a service that was read.
  - **Found by the first CI run and repaired:** on Linux the new checks had no network for a server on the same computer, so they are a gate of their own, `report_frame`, with loopback only. On Windows today's report needs more than 8 seconds to load from a database. The title of a dialog was one pixel too low at 768 pixels. The recorded values of `tests/default_output.py` have the new page and its files; results, exit codes and lists of files are equal.
  - **Images, 17 views in both themes at 1440 and 390 pixels:** equal, except Resources Details (2 pixels higher), and the smoothing of the letters of one button in the history at 390 pixels.
  - **Found by the later CI runs and repaired,** all in the checks and not in the report: days until expiry were compared to a hundredth of a day; the styles of the other theme were not waited for; the small report server of the checks answered one request at a time, and a waiting connection stopped a file of the page. The last one was shown with a slow server on this computer, but the failure of the CI itself was not repeated here.
  - **CI, run [53113639121](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53113639121) on `395cf4857`:** all gates pass on Linux and Windows, with the full suite, the installed package and the 102 reference images. Six of these are new: Resources Details, 2 pixels higher (E-105).
  - **Seconds on Linux, median of three,** run 53059304792 with the former frame and run 53113639121 with the new one. Different machines, so small differences say nothing. The list of a finding comes from the old pages in both.

    | Resources | Open, before | Open, now | List of the largest finding, before | Now |
    |---:|---:|---:|---:|---:|
    | 300 | 1.51 | 0.42 | 0.30 | 0.45 |
    | 1,500 | 4.18 | 0.55 | 1.68 | 1.68 |
    | 6,000 | 14.64 | 1.08 | 21.56 | 25.89 |
- **Repaired after the switch, 2027-01-01.** A scan waited for the disk once for each of the 31 copied files of the viewer, which made the Windows CI slower by minutes. Only the results, the exceptions and the page wait now.
  Two tests count the waits; the measurements are in `MODERNIZATION_PROGRESS.md`.
- **Repaired after the switch, 2027-01-01.** The same commit failed in the next CI run, 53114313569 on `main`, in `report_frame`: contrast 1.22 on the dashboard. With reduced motion, the styles made every transition very short instead of switching it off, so each element got one, and on a slow computer the numbers kept the colour of the dark theme for a moment. A reader could see this too. Transitions and animations are off now. A new check loads the light dashboard five times with a processor slowed six times; it fails with the former styles. Cause found by the session of PCI-06.
- **Step 9, not done:** it waits for the owner's word, as [ticket 129](129-remove-old-frame.md).

### Differences for the owner's approval

Approved by the owner on 2027-01-01 (E-105).

| | Today | New |
|---|---|---|
| Service with an unknown status or none | Green, without a word | "Not verified", or the word with "(not verified)". With findings but no status: "Issues found" |
| "Passed" with gaps | "Passed" | "Incomplete" |
| Type of resource that was not read | 0 | "not read" |
| Service that was not read; address that does not exist (W2) | Empty page | Says so |
| Forward after Back to the dashboard (W1), title of the tab (W4), rows of the Resources Details file (W3) | Broken, always the same, 5 of 8 rows | Repaired |
| Value in a CSV file that starts like a formula | As it is | A `'` in front |
| Export Exceptions in a report from the report server | Not compared | Names the file instead of saving an empty one |
| Resources Details | | 2 pixels higher |
| Old pages | | The list "Better than today" in [ticket 128](128-bridge-for-old-pages.md) |

## Tests

- Visual gate, keyboard, contrast, print, narrow screens, `file://` and server.
- Hostile values in every part of the frame; results of schema 0 and 1; a provider without `metadata` for a group.
- Budgets for 300, 1,500 and 6,000 resources: opening is not slower than today.
- The pages of AWS, Azure and Google Cloud open in the new frame.

## Acceptance

- No visible difference without approval.
- The checks for keyboard, contrast, print, narrow screens, `file://` and server pass.
- No inherited line in the new files, a ledger entry for each part, no exception to the limits for size and complexity.

## Rollback

Revert the commit of the switch (decision F). Both frames read the same results, so a report can be made again with the former one.
