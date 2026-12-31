# External contracts

What users, scripts and old reports depend on, and what therefore stays stable during and after the PCI programme (decision E-07,
[charter](../../.scratch/pci-programme/spec.md): "compatibility"). Written on 2026-12-25 from generated files, command output and exit codes of synthetic scans, **not** from the code
that produces them ([reason](PCI-01/PCI-01-LICENCE-ASSESSMENT.md#limits-of-the-case-for-this-project)). The tests in `tests/contract/` check it.

General rule: **add, never change.** A field, value, flag, file or ID that is described here keeps its name and meaning. A reader ignores what it does not know.

## Files of a report

| File | Content |
|---|---|
| `NAME.html` | Report page; loads the files below and the `inc-*` folders beside it |
| `scoutsuite-results/scoutsuite_results_NAME.js` | Line 1 is `scoutsuite_results =`, the rest is one JSON object |
| `scoutsuite-results/scoutsuite_results_NAME.db` | The same object in SQLite, one row for each top-level field; instead of the `.js` file with `--result-format sqlite` |
| `scoutsuite-results/scoutsuite_exceptions_NAME.js` | Line 1 is `exceptions =`, then a JSON object; `{}` without exceptions |
| `scoutsuite-results/scoutsuite_errors_NAME.json` | JSON list of the errors behind these results. Only when errors were logged, or as an empty list in the place of an earlier file. After `--update` it keeps the errors of services that were not read again, and after `--local` all |

A results file appears completely or not at all. A scan that cannot write its files leaves the earlier ones as they were. Since [ticket 40](../../.scratch/pci-01r/issues/40-results-writer.md)
results, exceptions and errors are replaced together. Results without a `collection_status`, and results that claim to be complete and list a gap, are not written (exit code 109).

A reader takes the file as data: another first line, a name that occurs twice in one object, `NaN`, and more than 100 levels or 1 GiB are errors. Spaces in the first line have no meaning, and a file for `--exceptions` can have another one. SQLite values from before
2026-12-24 are in a format of Python; only text, numbers, lists and objects in it are read.

## Results, schema 1

`report_schema_version` is `1`. A file without this field is schema 0 and stays readable. A reader refuses other versions. `tests/contract/schema.py` lists all required fields and
types.

| Field | Meaning |
|---|---|
| `provider_code`, `provider_name`, `account_id` | `aws`, `azure`, `gcp`, ...; the assessed account, tenant or project |
| `service_list`, `services` | Assessed services; for each service its inventory, `findings` and `filters` |
| `last_run` | `time`, `version`, `ruleset_name`, `ruleset_about`, `run_parameters`, and `summary` for each service |
| `collection_status` | `status` is `success` or `partial`; `complete`; `issues` lists every gap with `scope`, `status`, `reason_code` and, if known, `region` |
| `services_from_earlier_run` | Only after `--update`: time of collection of every service that was taken over from the earlier report |
| `metadata` | Display data for the viewer |

The reason code `UnreadableValue` in `issues` means that an object of the provider's SDK showed no fields. It is `{}` in the results.

`result_format` is always `json`, also in SQLite files. Do not use it to recognise the format.

A finding, `services.SERVICE.findings.RULE`:

| Field | Meaning |
|---|---|
| `level` | `danger`, `warning` or `review` |
| `items`, `flagged_items` | Item paths, and their number |
| `checked_items` | Number of evaluated objects |
| `assessment_status` | Absent when evaluated. `incomplete`: data was missing, so no flagged item does **not** mean secure. `not_applicable`: nothing to evaluate. `review`: a person decides. Every finding of level `review` has it, unless it is `incomplete` or `not_applicable`. Rules that depend on a policy also have it with nothing to evaluate. Reports from before 2026-12-31 have it only for these rules |
| `excepted_items` | Items that an exception removed from `items` |
| `item_keys` | Only if an item is an element of a list: one key for each item, or an empty string |
| `undetermined_items` | Items for which a value was missing. The finding is then `incomplete` |
| `uncertain_exceptions` | Excepted items whose exception names a position without a key |
| `evaluation_summary` | For rules with an evidence policy: counts of `secure`, `insecure`, `unknown`, `not_applicable`, and the observations |

Example: `"s3-bucket-no-versioning": {"level": "warning", "items": ["s3.buckets.ID"], "flagged_items": 1, "checked_items": 2, ...}`

## Identifiers

| Identifier | Form |
|---|---|
| Rule ID | Rule file name without `.json`, for example `s3-bucket-no-versioning`. Rules with arguments may form it from them: `s3-bucket-AllUsers-read` |
| Item path | Names joined by `.`, from the service to the object or its setting: `ec2.regions.eu-west-1.volumes.vol-1.encrypted`. In a list the name is the position, which changes when the order changes |
| Resource ID | The provider's ID or ARN; objects without one get `scoutid-` and a hash of the name |
| Item key | `k1:` and 32 hexadecimal digits, made from the content of a list element. It stays when the order changes |
| Exception | `{"SERVICE": {"RULE": ["ITEM PATH", "ITEM PATH KEY", ...]}}`. With a key, the key decides. A path without a key works as before |

## Exports

`scout-report export --format csv|jsonl|sarif|ocsf` and `scout-report compare`; fields in [report-tools.md](../report-tools.md). Names of formats, columns and the fingerprint
`scoutsuiteFinding/v1` stay. `scoutsuiteFinding/v2` stands beside it and
follows the content of list elements. Rows in JSONL have the additional field `resource_key`.

`scout-report export-security-report` writes a file for Piarun Security Report and `send-security-report` sends it, by [contract v1](../../.scratch/cloud-report-integration/contract-v1.md). Exit codes: 0 done, 2 nothing
written or sent, 3 refused by the receiver, 4 outcome unknown. [Fields and use](../security-report-integration.md).

## Command line

`scout PROVIDER` with the flags of `--help`, and `scout-report`. Python: `ScoutSuite.__main__.run` and `run_async` with their present keyword arguments, until PCI-11.

`last_run.run_parameters.engine` names the engine that evaluated the rules, today always `piarun`. A report without it was made by the engine of Scout Suite. The option `--engine` existed on 2026-12-26 only, between tickets 94 and [100](../../.scratch/pci-01r/issues/100-remove-the-old-evaluation.md).

| Exit code | Meaning |
|---|---|
| 0 | Finished; no error was logged |
| 101 | Authentication failed |
| 102, 103 | Provider or report could not be prepared |
| 104 | Collection failed, local data could not be read, or the preflight was not possible |
| 105 to 108 | Preprocessing, rules, display filters or postprocessing failed |
| 109 | **The report could not be written.** Since PCI-02A this includes a results or exceptions file that could not be written; before, such a scan ended with 200 |
| 130 | Interrupted |
| 200 | Finished; errors were logged |
| 201 | With `--strict-completeness`: finished, but evidence is incomplete |

`--local` works for AWS. For other providers it ends with 102 and changes nothing (observed 2026-12-25). It keeps the gaps of the saved report. A report
without `collection_status` gets the gap `EarlierReportWithoutStatus` and is incomplete, with `--local` as with `--update` (since PCI-02A).

109 is checked before 200 and 201, because without a report there is no result to describe.

## What may change

New fields, levels of detail, rules, formats, flags and exit codes for new situations. Order of keys, spaces, wording of messages and titles, layout of the page. Everything inside
`ScoutSuite` that is not named here.
