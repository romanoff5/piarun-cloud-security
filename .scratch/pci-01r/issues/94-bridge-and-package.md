# 94 — Bridge, option and package

Status: done
Phase: PCI-04. Size: M. Blocked by: [93](93-engine.md). Session: any; the bridge belongs to the old side.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A user can select the new engine; without the option nothing changes.

## Scope

- `ScoutSuite/bridge/`: collected data to the model, findings to results schema 1, over `piarun.contracts`.
- The option of decision B. The name of the engine stands in the run parameters of the report.
- `piarun` becomes part of the wheel and the source distribution, with notices and the checks of installed packages.
- A gap that the bridge does not know makes the service incomplete.

## Tests

- Without the option: reports equal byte for byte, apart from times.
- With the option: schema, exports, exceptions, `--update`, saved reports in both formats.
- Installed wheel on Linux and Windows; import boundaries.

## Acceptance

- Existing options, exit codes and files are unchanged.
- Every known kind of gap arrives in the finding.

## Inherited lines

The bridge is new code on the old side and counts 0.

## Rollback

Remove the option; the bridge has no other user.

## Part 1, without the engine (2026-12-26)

- `piarun` is in the wheel and the source distribution. `tools/verify_distribution.py` compares both packages with the source, file by file, refuses modules that are not in the source, and loads and
  uses `piarun` before anything of `ScoutSuite` is loaded. It runs in the CI for the wheel and the source distribution, on Linux and Windows.
- [`test_default_output.py`](../../../tests/test_default_output.py) holds today's behaviour: 19 synthetic scans with exit code, files and a digest for each part of the report, the options, and the
  parameters of the Python functions. Left out: times, item keys (they can contain a time), the order of gaps, and the paths and line numbers of errors.
- [`test_collection_gaps_arrive.py`](../../../tests/test_collection_gaps_arrive.py) holds the list below.

## Part 2, bridge and option (2026-12-26)

`scout PROVIDER --engine inherited|piarun`. Without it, nothing of `piarun` is loaded, and the report has no new field.

| Check | Where |
|---|---|
| All 19 synthetic scans, a policy profile and a benchmark profile leave the same exit code, files and results with both engines. That includes exceptions, `--update`, `--local`, JSON, SQLite and `--strict-completeness`. Only the order of items in a list may differ | [`test_engine_option.py`](../../../tests/test_engine_option.py) |
| Exports and the comparison of two reports see no change between the engines | Same file |
| All 25 kinds of gaps arrive, also G-21 to G-24, which the inherited engine loses. A gap with a name or status that nobody knows makes the services incomplete | [`test_bridge_gaps.py`](../../../tests/test_bridge_gaps.py) |
| An error in the new engine, or a ruleset that cannot be read, ends with exit code 106 and no report | `test_engine_option.py` |
| The installed package evaluates the default rulesets of AWS, Azure and Google Cloud with the new engine | `tools/verify_distribution.py`, in the CI for wheel and source distribution on Linux and Windows |

[Full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51878750192) for `e89129cb5`: 6,403 tests on Linux and on Windows, wheel and source distribution installed on both.

Time for 1,500 resources: 2.1 s with the bridge, 4.6 s with the inherited engine (one computer, two runs each).

**What differs from the design below**

- G-18 to G-20 still come from the coverage matrix, which runs after the rules for both engines. In the inventory as well, they would mark flagged findings as incomplete, which today's report does not.
- Names of the SDK are translated by the table of the permission preflight. It also knows that `vpc` is read through `ec2`.
- `run()` and `run_async()` have no parameter for the engine: only the command line has the option. Both functions are at the limit of the architecture ratchet, and another parameter needs an exception by the owner.
- If the scanner could not read a rule that `piarun` can read, nobody checks its evidence, so its finding is incomplete.
- The fields of policy profiles moved from the loop of the inherited engine to a function that both engines use. The inherited engine judges as before.

**For the owner**

| Question | What happens now |
|---|---|
| X-35: `detailed.json` for AWS has one entry with `versions`. The inherited engine makes `ec2-security-group-opens-SSH-port-to-all-in_use` (danger) and `-not_used` (warning) of it | `piarun` makes one rule `ec2-security-group-opens-SSH-port-to-all` with level danger. No insecure item is lost, but the IDs and one level change, and exceptions for the two IDs have no effect. [RULE-FORMAT.md](../../../docs/pci/RULE-FORMAT.md) calls `versions` a note. A change belongs into `piarun` or the ruleset |
| `cis-1.1.0` for Google Cloud names two rule files without `.json` (X-25) | With the new engine **every** finding of such a scan is incomplete, because nobody knows the service of the two files. Both this and X-35 were decided and repaired in [ticket 95](95-compare-both-engines.md) (E-45, E-46) |
| Is an option for Python programs needed before the new engine becomes the default (ticket 99)? | They could not go back |

Not tested: Kubernetes, DigitalOcean, Aliyun and Oracle Cloud with the bridge ([ticket 95](95-compare-both-engines.md) compares all rules), and real accounts.

## Kinds of collection gaps

"Sample" is the name in [`gap_samples.py`](../../../tests/gap_samples.py), or an older test. Ways into a finding today:

- **Scope:** before the rules run, the names of all gaps are collected. A gap of the service, or of `assessment` (everything), makes each finding of the service incomplete.
- **Item:** one item is unknown, and only this finding is incomplete.
- **Matrix:** the coverage matrix is built after the rules, for scans of AWS only. A Region without complete data makes each finding without a flagged item incomplete.

### Gaps that arrive

| ID | Kind | Recorded in | Status, scope, reason | Way | Sample |
|---|---|---|---|---|---|
| G-01 | A list is refused, not supported, or fails | `aws/facade/utils.py`: all pages of a list, `record_listing_failure` | `denied`, `unsupported`, `failed`; service; `AccessDenied`, `Timeout`, `MalformedPage`, `ClientConstruction`, or operation and error code; mostly with Region | Scope, matrix | G-01, three |
| G-02 | A later page fails | `aws/facade/pagination.py` | `partial`; service; `AccessDenied`, `Throttled`, `RepeatedToken`, `PageLimitExceeded` and others; no Region | Scope, matrix | G-02 |
| G-03 | A detail of a resource is refused | Facades of the services | `partial` or by error; service; a name such as `QueueAttributes` | Scope, item, matrix | G-03 |
| G-04 | A record is malformed, double, of unknown kind, or numbers do not fit; a limit was reached; the DNS check failed | Facades and collectors of the services, `ScoutSuite/__main__.py` for DNS | `partial`; service; own names such as `InvalidCluster`, `CoverageCountMismatch`, `DnsDomainLimit` | Scope, matrix | G-04 |
| G-05 | A list that belongs to another service is incomplete | `record_incomplete` in `aws/facade/utils.py` | `partial`; the service that needs the list; `DescribeVpcsIncomplete` | Scope, matrix | G-05 |
| G-06 | The collector of a service ends with an error | `base/services.py` | `failed`; service; `ServiceFetchFailed` | Scope, matrix | G-06 |
| G-07 | The collector of one kind of resource ends with an error | `base/resources/base.py` | `failed`; service; `ResourceFetchFailed.KIND`; Region if known | Scope, matrix | G-07 |
| G-08 | Work on one resource ends with an error | `providers/utils.py` | `failed`; `assessment`; `ChildTaskError` | Scope: **every** service | G-08 |
| G-09 | The Regions of AWS are not known | `aws/facade/base.py` | `partial`, `failed`; **`aws`**; `RegionOptInUnverified`, `RegionModelUnavailable` | **Matrix only**: no service has the name `aws` | G-09 |
| G-10 | As G-01, with the name of the service in the SDK: `lambda`, `events`, `kafka`, `macie2` and others | As G-01 | Scope is the name in the SDK. `account` and `resourcegroupstaggingapi` have no counterpart; an error of the service itself is logged beside them (G-11) | Scope, over `COLLECTION_SCOPE_ALIASES` | `test_p6h_collection_gaps.py`, `test_gap_under_the_sdk_name_...` |
| G-11 | An error is only logged during collection. Usual for all providers but AWS | `core/logged_errors.py` | `partial`; service; `UnclassifiedError`, if the service has no other gap | Scope | G-11 |
| G-25 | Google Cloud cannot list the projects. Only a warning until [ticket 103](103-d27-no-projects-is-a-gap.md) | `gcp/facade/base.py`, as G-11 | As G-11, for every service of the scan | Scope | G-25 |
| G-12 | Gaps of a service that `--update` takes over | `core/earlier_run.py` | As in the earlier report, with its rows of the matrix | Scope, matrix | G-12 |
| G-13 | Gaps of a saved report with `--local` | They stay in the results; `ProcessingEngine` reads them there | As saved | Scope, matrix | G-13 |
| G-14 | A saved report does not say what is missing | `core/earlier_run.py` | `partial`; `assessment`, or the service with `--update`; `EarlierReportWithoutStatus` | Scope | G-14 |
| G-15 | A value is absent | `core/undetermined.py`, when a rule needs it | `partial`; service; `RuleEvidenceUnknown` | Item | G-15 |
| G-16 | The evidence of an object is unknown, for example because of a field `..._collection_status` | `core/rule_evidence.py` | `partial`; service; `RuleEvidenceUnknown`, with Region | Item | `test_rule_status_propagation.py`, `test_rule_evidence_gap_stays_with_its_rule_in_any_order` |
| G-17 | A rule ends with an error | `core/processingengine.py` | `failed`; service; `RuleEvaluation` | This finding only | G-17 |
| G-18 | A request was refused or failed, and the collector says nothing | Counters of requests in `core/run_context.py` | No gap in the results; row of the matrix `DENIED` or `PARTIAL` | Matrix only | G-18 |
| G-19 | No request succeeded in a selected Region, or no evidence was checked | `aws/coverage_matrix.py` | No gap; row `UNKNOWN` or `NOT_ASSESSED` | Matrix only | G-19 |
| G-20 | A Region has a field that says "partial", "denied" or similar, such as `trails_inventory_status` | `aws/coverage_matrix.py`, from the data | No gap; row `PARTIAL` with `collector_gaps` | Matrix only | `test_aws_coverage_matrix.py`, `test_explicit_collector_partial_page_...` |

### Gaps that do not arrive with the inherited engine

The findings look clean. [X-30 and X-33](../../../docs/pci/PCI-02/DISAGREEMENTS.md). Without the option this stays as it is.

| ID | Kind | What the report says today | Sample |
|---|---|---|---|
| G-21 | An error is logged after collection, for example while data of several services is joined, or without a service | Exit code 200. A gap `assessment`, `UnclassifiedError`, **only if there is no other gap**; no finding knows it | G-21 |
| G-22 | An inventory is `null` where a rule expects objects | As G-21 | G-22 |
| G-23 | An inventory that a rule names is not in the results | **Nothing.** Complete, exit code 0 | G-23 |
| G-24 | A rule file cannot be found or read | As G-21. The finding is not in the report | G-24 |

How the list was made: all calls that record a gap or log an error in `ScoutSuite/` (85 direct ones in the providers, 110 over the two helpers of G-01 and G-05), and all warnings. Warnings of AWS that a
bucket, table or key has disappeared since it was listed are no gap, or leave a value without content (G-15). Not a gap: services and Regions that the user left out (`SKIPPED`).

## Design of the bridge

`ScoutSuite/bridge/` has no judgement of its own. Tried on 2026-12-26 with synthetic reports of AWS, Azure and Google Cloud and the contracts of `398ddac27`: the inventory comes back unchanged for `iam`, `s3`, Azure and Google Cloud.

| Module | Does |
|---|---|
| `gaps.py` | All gaps before the rules run, as `issues` of schema 1 |
| `collected.py` | The data of the provider as an object of schema 1 without findings, then `from_schema_1`: account and inventory |
| `rules.py` | Ruleset, folders of rules, account number, address ranges and time for the reader of `piarun.rules` |
| `findings.py` | Findings with `to_schema_1`, and the fields that only the old side knows |
| `run.py` | The order of these steps. The only one that `ScoutSuite/__main__.py` calls |

**Steps with `--engine piarun`**

1. Collection and preprocessing are the same as today.
2. `gaps.py` makes the list:

   | Source | Place in the model |
   |---|---|
   | Recorded gaps, and those of a saved report, without `RuleEvidenceUnknown` and `RuleEvaluation` (G-01 to G-14) | The service after `COLLECTION_SCOPE_ALIASES` and the names of the coverage matrix |
   | Scope `assessment`, `aws`, or **any name that is no service of the provider** | The whole account, so every service is incomplete. `piarun.contracts` alone would file `aws` under a service of this name, and no finding would see it |
   | A status that schema 1 does not know | `partial`, done by `piarun.contracts` |
   | Every logged error that no gap of its service explains; without a service: the whole account (G-11, G-21) | Service or account, `UnclassifiedError` |
   | Counters of refused and failed requests, Regions without an answer, fields of the collector (G-18 to G-20), and rows of the matrix that `--update` or `--local` keeps | Service and Region |

   Errors that are logged later, while findings are made or written, are added to the gaps of the results, and exit code 200 stays.
3. `collected.py` passes values through the encoder of the report, so that both engines see what a saved report has. Secrets stay where the collectors leave them out; the bridge reads nothing else.
4. The engine evaluates.
5. `findings.py` puts only the `findings` of the new object into the data of the provider. The inventory is **not** written back. The old side adds `path`, `dashboard_name`, `service`, `id_suffix`,
   `class_suffix`, `display_path`, `compliance`, the fields of policy profiles, `item_keys`, and, until tickets 96 to 98, `evaluation_summary`, `confidence_assessment` and `finding_cards`.
   A finding is incomplete if the engine **or** the evidence says so, and never the other way round. An unknown item is recorded as `RuleEvidenceUnknown` as today, so that completeness, matrix and
   `--strict-completeness` stay right.
6. Display filters, exceptions, coverage matrix, summary and writing are the same code as today for both engines. An exception hides the same items, because paths and keys are the same.

`last_run.run_parameters.engine` names the engine, only if the option was given; without it the report has no new field. A saved report keeps the engine that made its findings, and `--local` evaluates again
with the engine of the new run.

**An error in the bridge itself** ends the rules stage like today, with exit code 106 and no report. It never falls back to the inherited engine silently.

### Interface that the bridge expects

Read in the unpublished work of tickets 91 to 93 on 2026-12-26, and to be checked again when it is on `main`:

| Part | Use |
|---|---|
| `piarun.rules.RulesetReader(RuleFolder(folders), RangeFiles(...), now).read(content, name)` | Rules, and a list of problems. A file that cannot be read is an incomplete finding (G-24) |
| `Ruleset.gaps(account)` | Gaps of the ruleset itself |
| `piarun.engine.AssessmentEngine(key_of).evaluate(account, inventory, rules)` | One finding for each rule. A path that no object has is a gap (G-22, G-23) |
| `piarun.contracts.from_schema_1`, `to_schema_1` | The only place with field names |

The bridge passes the ruleset as an object that the old side has already found and checked, so options such as `--ruleset`, `--ip-ranges` and policy profiles keep their messages and exit codes.

**No change of `piarun` is needed for this design.** Note: with the contracts of `398ddac27`, `to_schema_1(..., carried)` lost the other fields of a service without resources when a finding was added
(`config` without recorders). The unpublished version keeps them. The bridge does not depend on it.

G-25 could not be repaired by a bridge, because the collector told nobody about the failure. [Ticket 103](103-d27-no-projects-is-a-gap.md) repaired the collector.

### Cost

6,000 resources: 0.7 s to the model and 0.2 s back, against 13 s that the inherited engine needs for the rules.
