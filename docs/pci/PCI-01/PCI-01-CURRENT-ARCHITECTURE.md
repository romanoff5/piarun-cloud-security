# PCI-01 Current architecture

Read from the code at the [audited commit](PCI-01-PROVENANCE-ANALYSIS.md#baseline) and checked with synthetic data. No cloud API was called.

## Life of a scan

```mermaid
flowchart TD
    CLI["scout: core/cli_parser.py"] --> RUN["__main__.run / run_async"]
    RUN --> CTX["RunContext: limits, errors, collection gaps"]
    RUN --> AUTH["authentication strategy, loaded by name"]
    AUTH --> PROV["provider, loaded by name"]
    PROV --> SVC["services config"]
    SVC --> RES["Resources / CompositeResources"]
    RES --> FAC["facades: the only SDK calls"]
    FAC --> SDK[("cloud API")]
    SVC --> DICT["to_dict: one nested dictionary"]
    DICT --> PRE["preprocessing: metadata.json callbacks, AWS correlations"]
    PRE --> ENG["ProcessingEngine: ruleset, rules, conditions"]
    ENG --> EVI["rule_evidence and finding_cards"]
    EVI --> EXC["exceptions"]
    EXC --> POST["postprocessing: summary, last_run"]
    POST --> MAT["AWS coverage matrix"]
    MAT --> ENC["encoder: JavaScript or SQLite"]
    ENC --> HTML["HTML report from templates and includes.zip"]
    ENC --> TOOLS["scout-report: comparison and exports"]
    HTML --> VIEW["viewer: file:// or loopback server"]
```

| Boundary | Entry points | Contract today |
|---|---|---|
| Command line | `scout`, `scout-report`, `scout.py` | Flags and exit codes: 0; 101-109 for a failed stage; 130 interrupted; 200 errors logged; 201 incomplete with `--strict-completeness` |
| Python | `ScoutSuite.__main__.run`, `run_async` | About 50 keyword parameters, repeated in six places of the file |
| Collection | `Resources.fetch_all`, facades | Dictionary keys, defined only by the code that writes them |
| Assessment | Rule and ruleset JSON | `path` with `id` wildcards, nested `conditions`, `_ARG_n_` placeholders |
| Results | `scoutsuite_results_<name>.js` or `.db` | Schema version 1; version 0 is the older format and is still read |
| Report | HTML, Handlebars partials found by resource path | File names and the results dictionary |

Configuration comes from flags, one environment variable for a backup threshold, rule files and `metadata.json`. Results are files; there is
no database or service. Logging and errors go through `core/console.py`. The wheel includes data files and installs all provider SDKs;
separate requirement files and locks exist for AWS only.

## Coupling

661 modules with 1,641 internal imports, of which 36 are inside functions.

| Finding | Evidence | Effect |
|---|---|---|
| One mutable dictionary is the resource model, the evaluation input, the results format and the viewer's data | `ScoutReport.save`, `ProcessingEngine.run`, Handlebars partials | A renamed key can break rules, reports, exceptions and comparison without an error |
| Shared code knows single providers | `providers/base` imports `aws/utils.py` and `output/html.py`; `core/finding_cards.py` and `core/findings_report.py` import AWS modules; `__main__.py` has AWS stages | A new provider or a separate AWS package needs changes in shared code |
| Import cycles | `aws/facade/base` with `dynamodb`; `gcp/facade/base` with `gke`; `coverage_reconciliation` with its `_deep` module | Import order matters |
| Loading by name | `__import__` for providers and authentication; `metadata.json` callbacks; `getattr` for optional facade methods; optional private AWS modules | Typing errors appear only at run time |
| Global state | `ERRORS_LIST`, `verbose_exceptions`, two context variables, cached loaders | Runs in one process need care; `RunContext` already limits this |
| Kubernetes and DigitalOcean reuse AWS, Azure and GCP code | Imports in `providers/kubernetes`, `providers/do` | They cannot be replaced or removed in isolation |
| Adding one AWS service touches many files | Commit `a216892c6`: 47 files | Slow and easy to get wrong |

Inherited design that works and is worth keeping as an **idea**: SDK calls only in facades, rules as data, a report that works offline.

## Data integrity

**Stable identifiers.** Resources use the provider's ID or ARN, or a hash of the name. A finding is identified by service and rule file name
without `.json`, plus an optional suffix. A flagged item is the path to the resource. An exception is service, finding and item path.

**Severity** is the level in the ruleset, not in the rule. **Aggregation** counts checked and flagged items for each finding and service.
**Deduplication**: one path is flagged once for each finding; different rules can report the same cause. **Compliance mappings** are in the
rules, rulesets and catalogs.

Observed with synthetic inputs under the offline guard. Rows marked "read" were found in the code but not run.

| ID | Behaviour | How seen | Consequence |
|---|---|---|---|
| D-01 | If a child collector fails while it is created, the error is dropped. The run had no error, no collection gap and the status `success`. The task results of `asyncio.wait` are never read (`providers/base/resources/base.py`) | Run | Missing resources look like an empty account |
| D-02 | A rule without an evidence policy counts a missing or malformed value as checked and not flagged. Confidence says `UNKNOWN`, but the count is the same as for a secure value | Run, Azure rule | False clean result. All 294 AWS rules of the default ruleset have a policy; the 378 default rules of the other providers have none |
| D-03 | If the results cannot be serialized, the JavaScript file stops after its first line (22 bytes), the SQLite file has no usable results, and the report is still created. The error is logged, exit code 200 | Run, JavaScript and SQLite | Empty report; an older results file of the same name is overwritten |
| D-04 | `--update` copies older services without their collection gaps. For Azure, a denied service changed from `incomplete` to `not_in_use`. AWS stays incomplete but loses the reason | Run | False clean result after an update |
| D-05 | Item paths contain list positions where the data is a list. After a reorder, comparison reported one new and one resolved item for the same rule | Run | False changes. By the same mechanism an exception can hide a different object |
| D-06 | `map_concurrently` returns results in order of completion | Run | Where the caller keeps the list, D-05 can happen without any change in the account |
| D-07 | `--local` assumes the partition `aws` when a provider has none | Read | Low; metadata only |
| D-08 | Rules, templates and results are opened in the encoding of the operating system | Read | Possible failure or wrong characters on Windows |
| D-09 | One deferred provider may keep diagnostic values that today's evidence rules exclude | Read | Reported to the owner directly |

D-01 to D-05 are in inherited code. PCI-01 does not change them.

**Report.** The viewer runs offline and escapes values. The local server listens on loopback only, limits response sizes and checks the origin.
SQLite results are read with a data-only decoder.

## Performance

Synthetic AWS data, seven services, default ruleset, Python 3.14.4 on a Windows laptop, single runs with other work in parallel. Use the
numbers for proportions, not as limits.

| Resources | Checked items | Load ruleset | Evaluate | Save report | Results | Whole report |
|---:|---:|---:|---:|---:|---:|---:|
| 30 | 266 | 0.22 s | 0.03 s | 0.12 s | 0.27 MB | 6.8 MB |
| 300 | 2,606 | 0.20 s | 0.16 s | 0.24 s | 2.2 MB | 8.7 MB |
| 1,500 | 13,006 | 0.25 s | 0.96 s | 0.54 s | 10.9 MB | 17.4 MB |
| 300, SQLite | 2,606 | 0.26 s | 0.19 s | 0.20 s | 2.2 MB | 8.7 MB |

Importing the program took 0.5 s. Peak Python memory for 300 resources was 19 MB.

- **Measured:** time and size grow about linearly. Evidence cards are half of the results file and rule observations a third, because both
  repeat resource data. Copying objects during traversal is the largest part of the evaluation time.
- **Suspected, not measured:** memory for very large accounts, since everything is in memory at once; collection time, which depends on APIs.
