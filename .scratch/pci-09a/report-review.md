# PCI-09A isolated Azure report review

[Programme charter](../pci-programme/spec.md) · [Ticket 27](issues/27-cli-report-compatibility.md) · [Bridge review](bridge-review.md) · [Assignment](authorization.md)

The owner assigned ticket 27 on local `ticket-50`. The baseline is `34b7992ab` and the implementation is `d16096d97`. No installed command and no
shared module selects the route. The compatibility route, its files, templates, rules and exceptions are unchanged.

## What it does

`python -m ScoutSuite.bridge.azure_cli` takes the flags of `scout azure`. Without `--adapter`, it calls the earlier route with the same arguments.
With `--adapter piarun`, it uses the independent route.

| Subject | Behaviour |
| --- | --- |
| Identity | One report for a tenant, with provider code `azure` and schema 1. A path is `SERVICE.regions.REGION.subscriptions.SUBSCRIPTION.KIND.ID` with the original ARM or Entra ID. |
| Additional field | `azure_details`, version 1: scopes with their own gaps, references, declared reads, disputed observations and what became of each exception. Other readers ignore it. |
| Files | The usual places, as `.js` or `.db`. The default name is `azure-tenant-TENANT-piarun`, so that neither route replaces files of the other. Without `--force`, existing files are kept and nothing is collected. If one file cannot be written or replaced, all earlier files stay. A killed process can leave new results beside the earlier page, and a folder `.staged-*`. A replay writes the results and the page again. |
| Page | Independently written HTML without a script. Its policy allows nothing but its own style. It needs no server. |
| Replay | `--local` runs the present rules over the saved evidence, without a credential or a connection. The writer checks that a file restores the exact inventory. Otherwise a replay is refused, as is a file that does not match its digest. Each read that the file does not have, or has in another API version, is a gap, and the rules that use it are incomplete. |
| Exceptions | An entry accepts exactly one item. An entry of the earlier route is used only through the verified storage HTTPS alias. All others stay in the file and are listed with a reason. A replay replaces other stored entries only with `--force`. |
| Flags that it does not support | `--update`, `--ruleset`, `--serve`, `--host`, `--port`, `--max-rate`, `--timestamp` and user passwords end the command. They work with the earlier route. With `--local`, flags that select services or subscriptions and a client ID or secret end it too, as do unknown services. |

Exit codes follow the [external contracts](../../docs/pci/EXTERNAL-CONTRACTS.md): 0, 101, 102, 104, 109, 130, 200 and 201. A gap that every run of the
collectors declares gives 0. A denied or failed read gives 200. With `--strict-completeness`, both give 201.

Without a token that Azure accepts, the command ends with 101 and writes nothing. If reads failed and no object of a subscription was read, `--force`
does not replace an earlier report, and the command ends with 104. Without an earlier report, it writes one that lists the gaps.

This adds no API call and no permission.

## Failures that it prevents

- **An exception could accept too much.** Several findings about one resource, such as the rules of a security group, had one path. An exception
  for one open rule accepted all of them, also rules that were added later. Each checked item now has a path of its own.
- For the same reason, a comparison would have shown "unchanged" when one open rule replaced another. It now shows one resolved and one new item.
- **Lost evidence.** Schema 1 keeps one observation for each path. With a path for each item it keeps all of them, without a change of the schema.
  This settles the open point of ticket 26.
- A refused subscription limits the findings of its services. It does not limit Entra ID.
- The general reader takes nested objects with an ID for resources. The replay reads by the declared kinds, so rules see what was collected.

## Verification

Offline runs with Windows Python 3.14.4, pytest 9.0.3 and synthetic answers, with `python -B -m pytest -q -p no:cacheprovider --tb=short`:

| Selection | Result |
| --- | --- |
| `test_azure_report_*.py`, `test_pci09a_azure_cli.py`, `test_pci09a_azure_report_tools.py` | 84 passed, on `d16096d97` |
| All other isolated and compatibility Azure tests | 148 passed, 328 subtests, on `d16096d97` |
| Schema, harness, ledger, import boundaries and M07 | 50 passed, on `d16096d97` |
| Mapping of accounts for all providers | 175 passed, before the commit with the same production code |
| Report export, command line, XSS, characterization, catalogues, security report contract | Passed in a set of 196, before the commit with the same production code |

- Nineteen safeguards were removed one at a time in copies, and a test failed for each.
- Architecture ratchet: 1,796 files, 0 problems. Ledger: 809 governed files, 129 entries. Import boundaries: 0 problems. Inherited lines against
  `34b7992ab`: 0 problems. The new modules parse with Python 3.11 grammar. `flake8` is not installed. A script found no unused import.
- Headless Chromium 153, offline: one request, for the page itself, no message in the console, and the page can be used by keyboard. An injected script
  did not run. No sideways scrolling at 390 and 1280 pixels.
- The report templates of all providers compile: 677 checks, and 1,212 rule texts.
- Planted secret values, the client secret and tokens are in no file and no output. Hostile names stay text.
- AWS, the scanner, `scout-report` and the shared parts load none of the new modules. A replay loads no Azure SDK.
- 4,000 synthetic storage accounts: about 1 s to write, 1 s for the page and 2 s for a replay, with a file of 9.4 MB and a page of 5.5 MB.

## Findings of a separate review

A separate session, which had not written the code, reviewed `cbc876112..2b98b1161` on 2026-12-31. It accepted ticket 26 and the tags, and rejected ticket 27.
It is the same model as the author, so this is no human review. The author reproduced all eight findings on the unrepaired code and repaired them
in `784c8c981`:

| Finding | Repair |
| --- | --- |
| **Blocker:** no report could be written for a subscription with policies or tags, which ARM normally answers | They are frozen values of the model. The synthetic subscriptions have them now. |
| **High:** a failed sign-in ended with 200, and with `--force` replaced a good report by an empty one | 101, and no file changes |
| **High:** a replay said "nothing to check" about something that the file has no read for | The rule is incomplete. A read that this version does not know prevents the replay. |
| Tags of a subscription that are named like a secret were kept | One filter for subscriptions and resources |
| With a partial list of subscriptions, rules looked clean | Every rule about subscriptions has the gap |
| A replay accepted a file with removed gaps, scopes or objects | SHA-256 of the content |
| Exceptions could be replaced without a successful run, or without `--force` | Files are staged and replaced with an undo, and other entries need `--force` |
| Flags and unknown services were ignored | They end the command with 2 |

On `784c8c981`, 301 Azure tests and 328 subtests passed, 35 more than before, and 76 tests of the shared schema, ledger, boundaries, M07 and ratchet.
All gates passed. Seventeen safeguards were removed one at a time in copies, and a test failed for each.

The same session reviewed `2b98b1161..7e7af76b6`. It closed seven findings and called the one about missing reads partly closed. Its verdict was "accept with
fixes", because of five new findings. They are repaired in `a3476ea22`, except for this document, which the next commit adds:

| Finding | Repair |
| --- | --- |
| **High:** a replay without the read of firewall rules called two open SQL servers secure. The first repair looked only at the kind of object that a rule starts from. | A gap with the key of each missing read, which is what rules ask for. A test removes each of the 70 reads in turn. |
| This document was never committed, because `.gitignore` has `report-*` | Added in spite of the pattern |
| With `--force`, a run that read nothing replaced a good report | 104, see above |
| A file that another program has open left copies of reports behind, with a wrong message | Only a failed undo keeps a copy. Checked with a real lock and a read-only file on Windows. |
| A killed process could leave a new page beside old results | The page takes its place last |

On `a3476ea22`, 382 Azure tests and 328 subtests passed, and the 76 shared tests and all gates again. Thirteen more safeguards were removed one at a time in
copies, and a test failed for each.

The same session reviewed `7e7af76b6..30c80ea67` and closed all five. Its verdict: ticket 27 can be accepted after the repair of one more finding, without
another full review. Commit `9adaed5d9` has this repair and the small ones:

| Finding | Repair |
| --- | --- |
| **Medium:** the page said "Every declared read was answered" when a replay or an empty list of subscriptions had added gaps | The page lists every gap of the results. It says this sentence only without any. |
| Built-in role definitions alone let `--force` replace a good report | They do not count as a read object. The message no longer says that reads failed. |
| The test of the 70 reads had no data for some rules | Its tenant now has open MySQL, PostgreSQL and SQL servers and a required flow log. |

On `9adaed5d9`, 390 Azure tests and 328 subtests passed, and the 76 shared tests and all gates again. Four more removed safeguards made a test fail. The
session has not seen this last commit.

## Targeted follow-up (2027-01-01)

Branch baseline `e89beee70` includes the accepted report repairs. The focused run rechecked sign-in, JSON/SQLite serialization,
missing-read replay, subscription scope, report page gaps, exception identity and rollback on write or replacement failure.
It identified one documented residual defect in replacement code. Credential-named tags could expose values in new reports
or in reports written by replay. The collection filter now recognizes credential suffixes and the missing credential names.
Replay reapplies the filter to saved resource, subscription and disputed observations before writing output. The original input
can still contain the values. [Microsoft tag handling guidance](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources)

The guarded Python 3.14.4 / pytest 9.0.3 selection passed 195 tests and 449 subtests. It used
`python -B -m pytest -q -p no:cacheprovider --tb=short` with these eight files:

- `tests/contract/test_azure_tags.py`, `tests/contract/test_azure_report_integrity.py`, `tests/contract/test_azure_replay_reads.py`
  and `tests/contract/test_azure_report_page.py`.
- `tests/test_pci09a_azure_cli_review.py`, `tests/test_pci09a_azure_bridge_parity.py`,
  `tests/contract/test_azure_rule_vault_settings.py` and `tests/contract/test_azure_rule_vault_network.py`.

The existing dateutil deprecation and Windows pytest teardown message remain. No prior accepted review was reopened.
Revert that follow-up to roll back the first tag repair. Accepted report fixes have their existing rollback below.

## Independent tag review (2027-01-01)

The [independent ticket 29 review](issues/29-independent-review.md#source-and-behavior-verdict-2027-01-01) reproduced a residual
tag filter defect. Explicit labels for SAS tokens and credential values could carry secret values through collection or replay.
The narrow fix recognizes those labels through the existing common filter. Ordinary tag metadata, including expiry and
rotation dates and owners, stays available. Confirmed synthetic coverage spans ARM resource and subscription tags and replay
of resource, subscription and disputed observations to JSON/SQLite and rendered HTML. The reviewer reran five targeted checks
and passed the repair. Revert this final stabilization commit to revert the added tag-name recognition.

Existing saved input reports can still contain previous values, and arbitrary innocuous tag names can contain confidential
material. Microsoft advises against storing sensitive values in tag metadata.
[Azure tag guidance](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources)

## Limits

- The digest shows damage. It is no signature: somebody who changes a report on purpose can calculate a new one.
- If the sign-in fails only after some objects were read, the report is written with gaps and the command gives 200. `--force` then replaces a better one.
- A folder `.staged-*` that a killed process left has copies of confidential reports. No later run removes it, because it can be the only copy.
- After a change of an API version, rules treat objects of the old version differently: some items stay flagged, others become unknown. Their findings are
  incomplete, so a new collection is needed.
- If the earlier report was empty too, the same failed run gives 200 the first time and 104 with `--force`.
- The 2027-01-01 repair filters known credential names and suffixes during collection and replay. Unlabelled secrets under ordinary tag names
  require source hygiene. Existing input reports may contain older values and must be treated as confidential.

- Tags of storage, network, compute and Key Vault were missing in `d16096d97`. Commit `f30982f1a` adds them for the 17 of 21 objects that have tags, with 24
  new tests. On that code, 266 Azure tests and 328 subtests passed, and all gates again. A tag that is named like a secret is left out, and nothing in the
  report says so. See the [operation evidence](infrastructure-operations.md#tags).
- The page lists every object, so very large tenants give large pages. More than 4,000 objects were not measured.
- Every report is incomplete today, because the collectors declare gaps for most services.
- If ARM changes the spelling of an identifier between two runs, exceptions still fit, but the shared comparison shows a new item.
- With `--force` and without `--exceptions`, an existing exception file of the same report is kept and not applied.
- Four earlier rules answer differently. The owner decided about them, see the [bridge review](bridge-review.md#equivalence). Their exceptions are not applied.
- The ledger entry of PCI-03 now names its 12 files. Its pattern also matched the new folder `piarun/contracts/azure/`.
- M11 is unverified on this computer, see the [environment evidence](foundation-environment.md). Live behaviour, packaging, Actions and the full suite were
  not checked.
- The other parts of this document are by the author, who had read inherited code of the command line and reports. A review by a person is pending in
  [ticket 29](issues/29-independent-review.md).

## Rollback

Leave `--adapter` out, or revert `9adaed5d9`, `a3476ea22`, `784c8c981`, `f30982f1a` and `d16096d97` in this order. Earlier report and exception files are not touched by either. There is no pushed or integration SHA.
[Ticket 49](../pci-01r/issues/49-aws-gate.md) still gates integration.
