# 42 — Viewer: resource pages

Status: done
Phase: PCI-07. Size: L. Blocked by: nothing. [41](41-viewer-shell.md) is done.
Approval: owner, 2027-01-01: all recommendations A to H are accepted (E-106), the twelve visible differences of step 2 (E-108), and differences 1 and 2 of step 3 (E-109). The removal (step 10) follows decision H.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

One renderer with a short declaration for each type replaces the shared and AWS partial templates of resource pages.

## Scope

- AWS and shared pages. Pages of the other providers belong to PCI-09A to PCI-10D; until then their reports open with the present pages.
- A field list for each resource type, taken from observed reports.
- "CSV" and "JSON" of a resource page.

Not in scope: pages of findings, attack paths as findings, and search ([43](43-finding-pages.md)); paging and large reports ([46](46-large-reports.md)); new fields in the results.

## What is there today

Measured on 2027-01-01 at `d0dddf026`, with the synthetic AWS reports of `tests/default_output.py` and `tests/appearance/results.json`. Every page was opened in a browser and its visible text was read.

| | Number |
|---|---:|
| Types of AWS resources with a page, in 52 services | 150 |
| Types with content in at least one synthetic report | 55 |
| **Types that no synthetic report shows** | **95** |
| Templates below `html/partials/aws` | 148 |
| of them inherited, to be replaced (P1, P2 in the [inventory](../../../docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv)) | 68 |
| of them our own (78 with P4 in the inventory, 2 newer ones) | 80 |
| Shared templates (28) and AWS summaries (7 of 10) that are inherited | 35 |

By the name of the template, the 150 types are:

| Template | With content | Without content |
|---|---:|---:|
| Inherited | 36 | 11 |
| Our own | 8 | 67 |
| None with the same name | 11 | 17 |

- **The comparison of today covers a third of the types.** A page without synthetic content could lose every field, and no check would notice. So the reports come first.
- **Today's pages do not show everything.** On 47 of 52 pages that could be compared, at least one text of the results is not in the visible text. Examples: `arn` of a network ACL, `SubnetId` and `LaunchTime` of an
  instance, `LatestDeliveryTime` of a trail. Some of them are only closed or written in another form, such as a date or a policy. The measurement does not tell these cases apart; step 1 does.
- Most pages have the same form: a list of names, and for each name a block "Information" with labels and values. Few are special: security groups, IAM policies and their users, S3 buckets, load balancers.

## Decisions for the owner

All accepted on 2027-01-01 (E-106).

| | Question | Recommendation | Why |
|---|---|---|---|
| A | One switch for all 150 types, or one for each group of services? | **One for each group.** A type with a declaration uses the new renderer, every other type keeps its old page through the bridge of [128](128-bridge-for-old-pages.md) | Each step can be reviewed and reverted alone. Nothing waits for the last type |
| B | What is a declaration? | **Data, without code:** title, sections, and for each field its path, label and one of a few kinds, such as text, date, list, policy, link to a resource. One JSON file for each service, checked by a test against a closed list of kinds | Data cannot run anything, and a field list can be compared by a program. A kind is code once and is tested once |
| C | How do the declarations get into the report? | **The writer puts them into one file** | `file://` cannot load JSON. The Windows CI has been slower since the new frame, which writes 31 more files for each scan; the cause is being looked for, and the result decides about details |
| D | What happens with our own 80 templates? | **Their field lists are converted, not invented again.** A session that may read them does it, after a check that no inherited line is in them | E-47: own work is not written twice. They cannot stay as they are, because Handlebars leaves with the old pages (E-104, A) |
| E | May a page show what is only in the results file today? | **Yes, in a closed section "All fields" at the end of each resource,** with every field that the page does not show above it | [AGENTS.md](../../../AGENTS.md) asks for complete evidence. A field that a collector adds later can then never be lost without a word. The results file has these values today, so the report contains nothing new |
| F | May a page look different? | **Only by the section of E, and by what you approve for each group.** Labels, order and values stay | 102 reference images hold the appearance. New images need your approval, as with ticket 41 |
| G | What do CSV and JSON contain? | **Every resource of the page, with every field,** also from the report server. If a part cannot be loaded, nothing is saved and a message says why | A file that misses resources without a word looks complete |
| H | When do the old templates go? | **After the last group, with your word,** together with [129](129-remove-old-frame.md) or ticket 43 | Until then, reverting one commit brings a page back |

## Who

| Role | Session | May read |
|---|---|---|
| Describes: synthetic reports, field lists, conversion of our own templates | One that may read the inherited report, such as that of ticket 128 | Everything. It writes no part of the renderer, and no text of an inherited template goes into a requirement |
| Writes: renderer, declarations for inherited types | The session of ticket 41 | The field lists, the observed pages, `piarun/`, the design system. No inherited template or script |
| Checks: compares old and new pages | The first one | Everything; changes no declaration |

This plan is from a session that has worked on inherited report code. For it, the session used the visible text of pages, names and sizes of files, and the inventory. It writes no code for this ticket.

## Steps

Each is a commit, or a short series, that can be reverted alone.

| | Step | Role | Proof |
|---|---|---|---|
| 1 | **Synthetic content for the 95 types, and a field list for all 150:** which value is visible, closed, written in another form, or missing | Describes | Every type has at least one resource in a report, or a written reason why not. A test fails for a new type without one |
| 2 | Renderer, kinds of fields, section "All fields", choice between new and old page; four simple types | Writes | Hostile names, tags and policies stay text; a missing value, `false`, `0` and "not read" look different; a broken declaration is an error and never an empty page |
| 3 | CSV and JSON of a page, from files and from the report server | Writes | Each resource once; formulas are text; a part that fails |
| 4 | Storage and databases | Writes | The field lists are equal or the difference is approved |
| 5 | Network: VPC, EC2, load balancers, with security groups | Writes | The same |
| 6 | IAM, KMS, with policies and who uses them | Writes | The same |
| 7 | Logging, messaging, compute and the rest of the inherited types; summaries | Writes | The same |
| 8 | The types with our own templates | Describes converts, writes puts in | The same |
| 9 | Full comparison and images in the CI | Checks | All 150 types, both themes, three widths for the special pages |
| 10 | Moved to PCI-11 (E-119). Removal, after your word (H) | Describes | Inherited lines fall, the package has no unused file |

Steps 1 and 2 can run at the same time. They touch different files: step 1 `tests/`, step 2 `piarun/report/viewer/`.

## Step 2: the four simple types

Started by the owner on 2027-01-01, as one step: after it the work stops and the owner sees the result. Every other type keeps its old page.

| Type | Why this one |
|---|---|
| `services.sqs.regions.id.queues` | Text, a date, a policy in a closed part, a value that can be absent |
| `services.sns.regions.id.topics` | A list inside a resource, more than one closed part |
| `services.ec2.regions.id.snapshots` | `true` and `false`, a number, an encryption key that can be absent |
| `services.rds.regions.id.vpcs.id.subnet_groups` | A type below a VPC, lists, and nothing is missing on the page of today |

- **What a page must show:** every field under `shown` and `closed` of `tests/data/page-fields.json`. Labels, order and the form of values are taken from the page in a browser (decision F), not from its template.
- **What goes to "All fields":** every field that the page does not show above it, also one that no list names. It is built when a reader opens it.
- **Three different things look different:** the value is not in the results, the value is `false`, `0` or empty, and AWS did not let the scan read it. None of them looks like a good result.
- **Choice of page:** a type with a declaration uses the new renderer; without one it uses the bridge. A declaration that is broken fails its test, and in a report it gives a message and never an empty page.
- **Compared by a program:** the fields that the new page shows are found in the same way as for the old one, by changing one value at a time.
- **Speed:** measured with 1,500 resources of one type, with "All fields" closed and open.

## Step 3: CSV and JSON

Started by the owner on 2027-01-01. Only for the types that have a declaration. All others keep the files of the old pages.

**Today,** read from the saved files of the four types on 2027-01-01, from a file and from the report server:

- One row, or one JSON object, for each resource that the address names: all, those of one Region, or a single one. Both sources give the same number of them and the same columns.
- Columns are the names of the first level of fields, each once. A value with parts is JSON in its cell. `false` is `false`, `null` is `null`, and a field that is not in the results is an empty cell.
- A text that begins like a formula has a quote in front.
- The file of a whole type is called `id.csv`, whatever the type is. That of a Region is called after the Region.
- No column says in which Region or VPC a resource is, unless the resource has a field for it.

**What step 3 must do** (decision G):

- **The same resources, fields and values as today,** compared by a program with the old files, for every address form and from both sources. Rows are in the order of the page.
- **All or nothing.** If one part cannot be loaded, no file is saved, and a message names the part. An answer that is too large is asked for in parts, as on the page.
- **Each resource once,** also if two Regions have a resource with the same name.
- **Names and values are untrusted:** formulas stay text in names of columns too, and the name of a file has no characters that a system refuses.
- **Nothing of the old scripts** is needed for these files. So the button works without the old pages.
- **Speed:** 1,500 resources of one type, from a file and from the report server. The page itself is measured from the report server too, because step 2 did not.

**Two differences to build and to put before the owner,** each in a commit of its own, so that one can be left out:

| | Today | New |
|---|---|---|
| Name of the file | `id.csv` | Says which type it is, and which Region if the address names one |
| Place of a resource | Not in the file | Region, and VPC where there is one. It never replaces a field of the resource that has the same name |

**Not to be built, only described for the owner:** a file says nothing if the scan could not read everything of a service.

## Progress

- **Accepted by the owner, 2027-01-02 (E-119),** with steps 1 to 9. Step 10, the removal of the former templates, is no longer part of this ticket. It belongs to the
  [retirement, PCI-11](../../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-11-legacy-retirement---effort-m). Until then the templates stay in the package, and the display filters and the other providers use them. The last
  full CI passed on `d28ce0fd8` on Linux and Windows.
- **Steps 5 to 9, 2027-01-01,** on the branch `ticket-42-network`. The owner has approved the differences (E-111). The owner has approved the 24 reference images that change (E-112). Integrated into `main` at `593de83c4`. Step 10 is not started, by decision of the owner. See [Result of steps 5 to 9](#result-of-steps-5-to-9).
- **Checkpoint, 2027-01-01:** steps 1 to 4 are published in `main` on GitHub, with the decisions E-106 and E-108 to E-110. The owner asked for it, with `[skip ci]`. Steps 5 to 10 are open, so the ticket stays open. The full suite, Linux and the reference images have not run for step 4. None of the 17 views of the reference images shows a page that steps 2 to 4 changed. [Interfaces for ticket 43](#interfaces-for-ticket-43).
- **Step 4, done 2027-01-01,** on the branch `ticket-42-storage`. In `main` at `9f710e366`. The owner has approved its differences (E-110). See [Result of step 4](#result-of-step-4).
- **Step 3, done 2027-01-01,** on the branch `ticket-42-files`. In `main`. See [Result of step 3](#result-of-step-3).
- **Step 2, done 2027-01-01,** on the branch `ticket-42-renderer`. In `main`. See [Result of step 2](#result-of-step-2).
- **Step 1, done 2027-01-01,** on the branch `ticket-42-plan`.
  - `tests/pages` writes reports with content for 147 of the 150 types, and `tests/test_report_page_types.py` fails for a type without content, without a reason or without a field list.
  - `tests/data/page-fields.json` has the field list of each of the 147 pages. `python -B -m tests.pages.fields` compares today's pages with it in about a minute; `--record` writes it again.
  - **How a field is judged:** one value of one resource is changed, the page is drawn again, and its text is compared. So a label or another form of a date does not matter.

| Fields of one resource on each of 127 pages | Number |
|---|---:|
| Can be read | 1,689 |
| In a part that a reader opens | 120 |
| Change only the look, such as a colour | 37 |
| **Are on no page, only in the results file** | **2,885** |

  10 pages miss nothing. Most is missing for the Regions of SSM (325), managed nodes (219) and load balancers of `elbv2` (165). `id`, `region` and `name` of inner parts are among the missing ones, so the number overstates what a reader lacks.

  **Limit of the method:** only one value is changed at a time, on one resource. A field that a page shows only together with another value, or only for other resources, counts as missing. So "missing" is a question for the group of pages, and not a proof.

- **20 pages have no details at all:** 18 are only a list of names, among them network interfaces, firewalls, accounts of the organization, and users, groups and permission sets of Identity Center. Two cannot be shown: `organizations.organizations` and `identitycenter.organization_coverage`. The new pages of these types need a field list of their own, which the owner approves with their group (decision F).
- **Found by it.** Five types stayed empty in every scan, which is a fault of the scanner or of the menu. The first two are repaired:

| Type | What happens | Effect |
|---|---|---|
| EventBridge buses, MSK clusters | The list of Regions asks the SDK for `eventbridge` and `msk`. The SDK calls them `events` and `kafka`, so each scan stops for both services with `ServiceFetchFailed` | Neither was ever read. The report said "failed" and not "passed". **Repaired** by [ticket 130](130-eventbridge-and-msk-are-read.md) (X-128) |
| Direct Connect connections | They are collected for each Region, and the menu looks for them without a Region | The connections are in the results file and on no page |
| ECR images | No list of images is stored where the menu looks; the scans of images are inside each repository | An entry in the menu that is always empty |
| EFS file systems | They are stored as `filesystems`, and the menu has `file_systems`. The entry is hidden | The file systems are in the results file and on no page |

  The other three are not repaired. The owner decides about them.

## Interfaces for ticket 43

What `piarun/report/viewer/js` offers to draw a resource, since steps 5 to 9. All are on `Piarun`. They need `dom.js`, `results.js` and `declarations.js`, and no former script.

| Function | What it does |
|---|---|
| `isDeclared(provider, type)`, `declarationOf(provider, type)` | Whether a type has a declaration, and the checked declaration. The second one throws if it is damaged |
| `groupsOf(type, resourceSource(results, stored))` | The resources of a type by place, from the file or from the report server (`stored` is `"db"`). Each one is `{key, fields, places, path, href}` |
| `resourceSections(resource, declaration, {rules, results, homes})` | The elements of one resource: its sections, and "All fields" at the end. `rules` is `declaration.unread`. `homes` can be left out, then a VPC has only its ID |
| `withOthers(results, declaration, groups, stored)` | `{results, homes}` with the names and lists of other services that these sections need. From the report server it asks for them, from a file nothing is missing. This is the context that ticket 43 asked for |
| `resourceName(resource, declaration)` | The element with the name. Not every declaration has `name`: some have `place` or `single` |
| `drawResources({path, type}, element, results)` | The whole page of a type, a place or a single resource. Gives the resources that it shows |
| `resourceFile(page, resources, format, place)` | `{name, text, media}` of a CSV or JSON file with these resources. `place` is that of the declaration |
| `shownValue`, `note`, `unread`, `isUnread`, `valueAt`, `isEmpty`, `isMissing` | One value, and the words for a value that is missing, empty or not read |

- **Use it for the resources of a finding:** `resourceSections` takes any resource with `fields` and `places`, so a finding page does not need `drawResources`.
- **Not there yet:** nothing marks the field that a finding is about. A list of items that spans several types has no function either.
- **Every AWS type has a declaration.** A finding page no longer needs the former pages for the details of an AWS resource.

## Result of step 2

SQS queues, SNS topics, EBS snapshots and RDS subnet groups have pages of `piarun`. The other 146 types keep theirs.

- **Parts:** `piarun/report/resource_types/aws/*.json` has the declarations. `declarations.js` knows the kinds of fields and sections, `resource_data.js` reads the results or asks the report server, `resource_values.js`, `resource_sections.js` and `resource_page.js` draw.
- **Files of a report:** seven more, whatever the number of types: five scripts, one style, and one file with all declarations. The report still waits for the disk three times.
- **No field is lost.** A program changes one value at a time: every field under `shown` and `closed` is on the new page, and every other field of these resources is in "All fields".
- **CSV and JSON** of the four types still come from the former pages, and are compared as before. Step 3 replaces them.

### What a reader sees differently

Approved by the owner on 2027-01-01, all twelve (E-108). None of them hides something that today's page shows.

| # | Page | Today | New |
|---|---|---|---|
| 1 | All | Fields without a place on the page are only in the results file | The closed section "All fields" has them (decision E) |
| 2 | SQS | "SQS-managed encryption keys" always says "Disabled", because AWS writes the value as text | The real value |
| 3 | SQS, SNS | A value that AWS did not let the scan read is blank; encryption says "False", and the number of subscriptions "0" | "Not read", in a dashed border |
| 4 | SQS, SNS, snapshots | A value without content is blank. Snapshots say "None" for most | "None", "(empty)" or "Not in the results", in italics |
| 5 | All | An empty list looks the same if AWS refused it | "Not read completely", if the scan has a gap for this service and Region |
| 6 | SQS | A queue without a policy has the heading only | "Details" opens what is stored, `{"Statement": []}` |
| 7 | Snapshots | The volume opens a dialog. If the volume is not in the report, the line is blank | A link to the page of the volume. If it is not in the report, its ID as text |
| 8 | RDS subnet groups | Nested values are in one column | They are indented |
| 9 | All, from the report server | Two resources at a time with "Back" and "Next", and a group "id" that does not exist | All resources at once, as from a file |
| 10 | All | "Hide group" cannot be undone, and the list stays short after a Region was opened | "Show all" brings everything back |
| 11 | All | An object where a text is expected is "[object Object]" | Its content as JSON |
| 12 | All | | Positions differ by 1 or 2 pixels |

### Speed

Time until 1,500 resources of one type are drawn, from a file, in Chrome or Edge on the computer of the owner. Median of 5, "All fields" median of 3. In milliseconds:

| Type | Today | New | Open one "All fields" | Open all 1,500 |
|---|---:|---:|---:|---:|
| SQS queues | 528 | 522 | 57 | 151 |
| SNS topics | 882 | 936 | 103 | 480 |
| EBS snapshots | 605 | 516 | 77 | 477 |
| RDS subnet groups | 954 | 936 | 107 | 202 |

The ranges of today and new overlap for every type, so there is no measurable difference. Opening one part takes that long because the browser arranges the whole page again. No limit was raised. Not measured: 1,500 resources from the report server, and 6,000 resources (ticket 46).

### Not checked

- The full suite, Linux, and the reference images. None of the 17 views shows one of the four types; new images belong to step 9.
- A screen reader, and Firefox or Safari.
- Real accounts. All data is synthetic.
- Two cases of `tests/test_m09b_sqlite_hardening.py` end with an error on this Windows computer, with and without this change: pytest puts the name of the test into an environment variable, which is too long.

## Result of step 3

`resource_files.js` makes the CSV and JSON files of every type with a declaration. The other types keep theirs.

- **The same content as before.** `tools/verify_resource_files.py` compares the files with those of the former pages, which are in the same report: 13 addresses (type, Region, VPC, single resource) from a file and from the report server, and more than 20 odd values, among them formulas in values and in names of columns, and a queue with the same name in two Regions.
- **All or nothing.** A file is made from the resources that the page has loaded, so it has what the page has. If a part does not arrive, or arrives damaged, the page says which one, and there is no button to save. An answer that is too large is asked for resource by resource.
- **Without the former scripts.** The buttons work when `Piarun.pages` is not there.

### Differences of step 3

The owner approved 1 and 2 on 2027-01-01 (E-109). Number 3 follows from the requirement and was not part of the question, so it is still open. Each of the first two is a commit of its own and can be reverted alone; both were tried. After it, record `tests/data/default-output.json` again with `python -m tests.default_output --record`.

| # | Today | New |
|---|---|---|
| 1 | The file of a whole type is `id.csv` for every type, that of a Region `eu-west-1.csv` | `sqs-queues.csv`, `sqs-queues-eu-west-1.csv`, `rds-subnet_groups-eu-west-1-vpc-1.csv`. A single resource has its ID at the end, as today. Characters that a system refuses become `_` |
| 2 | No column says where a resource is | "Region", and "VPC" for subnet groups, before all other columns, and in front of each JSON object. If a resource has a field with that name, the place is called "Region (place)" and the field stays |
| 3 | From the report server, no file if the list is larger than 8 MiB | A file, but slowly, see below |

**Kept as today, although it is odd:** a text in a CSV cell is written as in JSON, so a line break is the two characters `\n`, and a quote has a backslash. A program that reads these files may rely on it.

**Not built, for the owner to know:** a file does not say if the scan could not read everything of a service. The page does ("Not read", "Not read completely"). In the file such a field is `null`, like one that AWS left empty, and a Region whose list AWS refused has no rows. A reader who has only the file can take a gap for an answer. Fields such as `details_collection_status` are in the file, where the collector has them.

### Speed

1,500 resources of one type, on the computer of the owner, Chrome or Edge, in milliseconds. Opening: median of 5. Saving: median of 3.

| Type | Open from a file | Open from the server | Save CSV, file | Save CSV, server | Save CSV today, file | Save CSV today, server |
|---|---:|---:|---:|---:|---:|---:|
| SQS queues | 412 | 757 | 10 | 8 | 9 | 238 |
| SNS topics | 715 | 1,052 | 17 | 13 | 13 | 290 |
| EBS snapshots | 517 | 807 | 10 | 8 | 9 | 277 |
| RDS subnet groups | 780 | 1,844 | 7 | 7 | 8 | 604 |

JSON takes 4 to 6 ms. No limit was raised.

**Slow above 8 MiB, for [ticket 46](46-large-reports.md):** the report server refuses an answer of more than 8 MiB, which is about 10,000 SNS topics, and then the page asks for each resource alone. The server needs about 85 ms for any question, so 1,500 single questions took about 160 s. The former page shows two resources at a time, so it should not need the whole list; that was not measured. This is so since step 2. A solution needs a change of the server or pages of a list, and not of the files.

### Not checked

- The full suite, Linux, and a spreadsheet program. The CSV files were read with Python.
- Firefox and Safari. Real accounts; all data is synthetic.

## Result of step 4

13 more types have pages of `piarun`, so all 14 types of storage and databases with an inherited page have one. 17 types have a declaration, 133 keep their former page.

| Service | Types |
|---|---|
| S3 | buckets |
| DynamoDB | tables |
| ElastiCache | clusters, subnet groups, parameter groups, security groups |
| RDS | instances, snapshots, parameter groups, security groups; subnet groups since step 2 |
| Redshift | clusters, parameter groups, security groups |

**Not in this step:**

| Type | Why |
|---|---|
| DocumentDB clusters and snapshots, OpenSearch domains, RDS clusters, seven types of S3 (advanced), six types of Backup | Their templates are our own; step 8 converts them |
| `backup.regions` | No page with details and no field list. It needs a list that the owner approves (decision F), and belongs to Backup |
| `efs.regions.id.file_systems` | The menu looks for a name that the results do not have. Found in step 1, the owner decides |
| External attack surface of RDS and Redshift | One page for several services; step 7 |
| EBS volumes | A page of EC2; step 5 |

- **No field is lost.** The same program as in step 2 changes one value at a time. Everything that a page showed or had in a closed part is on the new page, and every other field is in "All fields". Fields that the new page had to have, and has:

| Type | Fields | Type | Fields |
|---|---:|---|---:|
| S3 buckets | 46 | RDS security groups | 8 |
| DynamoDB tables | 9 | RDS snapshots | 7 |
| ElastiCache clusters | 67 | RDS parameter groups | 6 |
| ElastiCache parameter groups | 6 | Redshift clusters | 18 |
| ElastiCache security groups | 7 | Redshift parameter groups | 6 |
| ElastiCache subnet groups | 9 | Redshift security groups | 6 |
| RDS instances | 23 | | |

- **New kinds,** each with tests: a date, a word with a capital letter, a value of the scan, several values in one line, a list, a note, a table, and the users, groups and roles that have a policy for a bucket. A field can depend on another one. One function decides what a page shows, and "All fields" has the rest.
- **Every difference is named in a program.** `tools/old_page_differences.py` lists them by type, and `tools/verify_old_pages.py` fails for any other one.
- **What the synthetic account does not have** is put into the results by `tools/storage_page_checks.py`: a bucket with everything a collector can store, questions that AWS refused, values of another kind in every field, and hostile texts in every value and name.
- **Files of a report:** two more scripts. CSV and JSON work for all 17 types, from a file and from the report server.
- **Inherited lines:** the same number as before. The former templates stay until step 10.

### Differences of step 4

Approved by the owner on 2027-01-01, all twelve (E-110). None of them hides something that today's page shows.

| # | Page | Today | New |
|---|---|---|---|
| 1 | All | A place without a value is blank | "None", "(empty)", "(empty list)", "Not in the results" or "Not read", as approved for the first four types (E-108, 3 to 5) |
| 2 | Redshift parameter groups | An empty "ARN:" before each parameter | It is gone |
| 3 | Redshift security groups | "AWS account ID" of an EC2 group is always blank | The ID |
| 4 | S3, bucket ACLs | The first column has no heading, rights are icons, the heading has a background | "Grantee", ✓ and ✗ as text, no background |
| 5 | S3, policies of IAM | Names open dialogs. Without users, groups or roles there is a heading only. If a policy or its holder is not in the report, the name is blank | Names are links to their pages, and policies inside a holder are text. "Not in the results" if there is nobody. The ID if there is no name |
| 6 | S3 | "Show all" | "Show all" and the number of buckets |
| 7 | S3, Object Lock, backup, and edges to other accounts | Paragraphs | Lines of a list, closer together and indented; notes are a little smaller |
| 8 | S3, RDS snapshots | Several values in one line have a space or a comma between them | A comma and a space |
| 9 | RDS, status | | Only the first letter is made large; the rest is as AWS wrote it |
| 10 | RDS, DynamoDB | A date that cannot be read is "Invalid date format" | The original text. The original time of every date is in "All fields" |
| 11 | All, from the report server | Two resources at a time. "Bucket census" is blank | All resources at once (E-108, 9). "Bucket census" has its value |
| 12 | RDS, DynamoDB, S3 | | The Region, the date of creation and the reasons of the backup section have a slightly different font |

**For the owner to know, a possible password in the results:** a pending change of the master password of a Redshift cluster is the field `PendingModifiedValues.MasterUserPassword`, and the SDK marks it as sensitive. The collector stores what AWS sends, so the field was in the results file, in CSV and in JSON before, and "All fields" shows it now too. AWS should send asterisks there; that was not checked. A repair belongs to the collector, which should store only that a change is pending. It is not part of this step.

### Speed of step 4

1,500 resources of one type, drawn on the computer of the owner, in milliseconds. Median of three, with the range:

| Type | Today, file | New, file | New, report server |
|---|---:|---:|---:|
| S3 buckets | 2,830 (2,745-3,360) | 2,744 (2,661-3,083) | 3,382 (3,163-3,492) |
| DynamoDB tables | 771 (754-1,013) | 1,246 (899-1,658) | 1,248 (1,161-1,252) |
| ElastiCache clusters | 4,493 (4,413-4,614) | 5,363 (5,095-5,700) | 7,188 (6,698-8,483) |
| RDS instances | 1,549 (1,385-1,688) | 1,349 (1,246-1,654) | 2,019 (2,004-2,091) |
| Redshift clusters | 1,019 (947-1,084) | 1,243 (1,088-1,650) | See below. 1,200 clusters, with another run beside it: 3,960 (3,948-4,052) |

ElastiCache clusters are about a fifth slower, because their page lists all 67 fields and each value is an element of its own now. DynamoDB and Redshift were slower in this run with overlapping ranges; with 300 resources each, one run per type, both were faster than before. The gate for speed and size passed with 300, 1,500 and 6,000 resources, one run each. No limit was raised.

**Above 8 MiB the report server is very slow, for [ticket 46](46-large-reports.md).** This is the limit that step 3 describes, and step 4 brings more types to it. It concerns only results in a database. The list of one place is too large from about 1,370 Redshift clusters, 2,700 buckets, 2,800 ElastiCache clusters, 3,200 tables or 4,900 RDS instances, calculated from the synthetic resources. The page then asks for each resource alone. With 1,500 Redshift clusters 100 answers took 32 s, so the page would need about 8 minutes, and it says only "Loading the pages…". The run was stopped there. The former page shows two resources at a time and does not need the whole list. A scan with the results in a file is not concerned.


### Not checked

- The full suite, Linux, and the reference images; they run in the CI after a push.
- The speed of today's pages from the report server, which show two resources at a time. 6,000 resources of one of these types (ticket 46).
- Markup from values in the page is checked in a browser by `verify_resource_pages.py`. The browser part of `verify_report_xss.py` does not run on Windows.
- A screen reader, and Firefox or Safari. Real accounts; all data is synthetic.

## Result of steps 5 to 9

All 150 types of the menu and the two summaries of whole groups have a declaration, 152 in all. `tests/contract/test_resource_types.py` compares them with the menu, so a new type without one is a failure.

| Step | Types | How |
|---|---:|---|
| 5 Network, 6 IAM and KMS, 7 the other inherited types, types without details, and the summaries | 65 | Written from what today's pages show |
| 8 Our own templates | 70 | Converted from 76 templates. Each was checked before it was opened: class P4 in the inventory, and no inherited line (decision D) |

- **No field is lost.** `tools/verify_page_fields.py` is new and part of the gate `report_frame`. For 149 types it changes each value, compares the words of the new page with those of the former one in their order, puts a value of a wrong form into each field, and hostile text into every value and name. Anything that is not named in `tools/page_words.py` is a failure.
- **Fields that are empty in most accounts** were found in another way: a program filled every empty field and looked what the former page does. It found 18 fields that the new pages did not have, among them the open ports of security groups and two fields of the S3 page that step 4 had published (IDs of backup jobs, ARNs of recovery points; they were in "All fields"). All are on their pages now.
- **Three types have no content:** `directconnect.connections`, `ecr…images` and `efs…file_systems`. The menu looks for a name that the results do not have. They have a declaration that shows every field, so they work as soon as the menu or the collector is repaired.
- **20 types had only a list of names.** They have a page with all fields now (decision F). Two of them, `organizations.organizations` and `identitycenter.organization_coverage`, could not be shown at all before.
- **Files:** CSV and JSON for every type. `tools/verify_resource_files.py` compares 565 addresses. A resource whose name is only in its address, such as an address of the attack surface, has it in the file as "address". For the password policy and the coverage of the organization the former files were damaged (one letter per column); the new ones have the object.
- **From the report server** the 146 pages of resources have the same text as from a file. Names behind IDs are asked for once per list.
- **Step 10 is not done.** The owner decided on 2027-01-01 that tickets 42 and 43 do not start the removal (`AGENTS.md`, single independent distribution). The pages of findings also still draw resources with the former templates until ticket 43 switches. Inherited lines: 38,103, as before.

### Differences of steps 5 to 8

Approved by the owner on 2027-01-01, all 17 (E-111). None of them hides a value: what has no line of its own is in "All fields".

| # | Page | Today | New |
|---|---|---|---|
| 1 | All | A place without a value is blank, "None" or "No date available" | "None", "(empty)", "(empty list)", "Not in the results" or "Not read", as approved before (E-108, E-110). Also the section "All fields", all resources at once from the report server, and commas in lists |
| 2 | 20 types without details, see above | Only a list of names, or an error | A page with all fields |
| 3 | IAM permissions | Actions, resources and conditions are partly "[object Object]" | A list in lists: action, who, resource, and the policy that grants it. Conditions can be opened |
| 4 | External attack surface, all services | One long list, "Public Address: …" | A list on the left and a block for each address. An address inside the VPC has a note |
| 5 | Instances, policies, trust policies, users of policies | Details, documents and names open dialogs | Parts that open in the page, and links to the page of the resource |
| 6 | Security groups | Services that use a group are headings without entries for some of them. For ICMP the heading is "Message types" | The entries are there. One heading, "Ports or ICMP types" |
| 7 | Security groups, network ACLs, domains of Route 53 | Advice: default security groups should have no rules; an ACL is not used; the top-level domain does not support locking | The advice is gone. Its facts are on the page. The one about domains was shown for every domain, also where it is wrong. The findings say what to do |
| 8 | CloudWatch alarms, VPCs, subnets, IAM groups, roles and users | The number beside a heading is 0 although there are entries, or although the results have no list | The real number, or "Not in the results" |
| 9 | Certificates (ACM) | "Extended Key Usages" repeats the key usages, and "In Use By" says "None" | The real values |
| 10 | Load balancers | Additional attributes are "[object Object]" | Their values |
| 11 | Lambda | "Last Modified: Invalid Date" | The text that AWS sent |
| 12 | Support access of IAM | "Attached to roles: [object Object]" | The names, with links |
| 13 | CloudTrail, EMR, KMS grants, Inspector coverage, SES identities | The bucket, the VPC and the security groups are names or blank; a grant has its ID twice; the type is "coverage" or "domain" | The bucket with its ID, links where the resource is known, one line for operations, and the type as AWS writes it |
| 14 | CloudFormation | Reason for an unknown deletion policy | The same in other words |
| 15 | API Gateway, EventBridge, ECS, SageMaker | A heading for each stage, rule or container | One section with an entry for each |
| 16 | S3 Access Grants, directory buckets, multi-Region access points | Lines that this type never has, always blank: bucket, account, network origin, policy | They are gone |
| 17 | All files | `id.csv`, `advanced.csv`, `summaries.csv` | Service and type, as approved for the first types (E-109) |

**For the owner to know, possible passwords in the results:** besides the Redshift field of step 4, the collectors store `AuthenticateOidcConfig.ClientSecret` of load balancer listeners and the passwords in `KerberosAttributes` of EMR clusters, as far as AWS sends them. AWS should leave them out or mask them; that was not checked. They were in the results file before, and "All fields" shows what is stored. **Threat:** who gets a report could read a credential. **Repair:** the collectors drop these fields. It is not part of this ticket, which changes no collector.

### Speed of steps 5 to 8

Copies of one resource, from a file, on the computer of the owner, one run each, in milliseconds:

| Type, 1,500 resources | Today | New |
|---|---:|---:|
| IAM roles | 6,488 | 3,941 |
| IAM policies | 3,388 | 1,376 |
| EC2 instances | 3,045 | 3,022 |
| Security groups | 5,774 | 3,725 |
| Lambda functions | 2,626 | 2,114 |
| WAF web ACLs | 4,535 | 3,681 |
| Network interfaces, only names before | 1,728 | 5,357 |
| Network Firewall rule groups, only names before | 1,487 | 7,509 |

With 200 resources each, 144 types together take 31 s instead of 52 s. Slower by more than a fifth are 17, most of them those that had only names before. The gate for speed and size passed with 300, 1,500 and 6,000 resources, one run each. No limit was raised. Above 8 MiB from the report server the limit of step 4 holds for these types too (ticket 46).

### Not checked

- Nothing of the CI is open. The full CI run 53203454004 at `593de83c4` passed on Linux and Windows, with the 24 new reference images that the owner approved (E-112) and with the preview of ticket 43. `main` was fast-forwarded to this commit on 2027-01-01.
- Three widths and both themes were measured for the bucket, security groups, IAM permissions and network ACLs, which have all kinds of parts, and not for each type.
- A screen reader, and Firefox or Safari. Real accounts; all data is synthetic.

## Tests

- Every field that is visible today is visible. The list of fields is compared by a program for each type, not by eye.
- Hostile values are escaped; the gate of ticket 41 against markup from values covers the new files.
- Azure, Google Cloud and the other providers keep their pages: the gates for old pages stay and pass.
- Speed: the limits of [BUDGETS.md](../../../docs/pci/PCI-02/BUDGETS.md) hold and are not raised.

On the computer of the owner only targeted tests; the full suite, Linux and the reference images run in the CI after a push that the owner asks for.

## Acceptance

- The field lists of old and new report are equal, or the difference is approved.
- No type of the 150 is without synthetic content, unless the ticket says why.

## Risks

| Risk | Answer |
|---|---|
| The Windows CI gets slower again | One file for all declarations (C), and the check that comes with the repair of the slowdown |
| "All fields" makes large reports slower | It is built when a reader opens it. Measured with 1,500 resources in step 2 |
| A special page does not fit into a declaration | It gets a kind of its own with tests, and not code inside a declaration |
| Ticket 43 needs the same parts at the same time | Ticket 43 starts after step 2, because finding pages show resources with the same renderer |

## Rollback

Revert the commit of a group, and its types use the old pages again.
