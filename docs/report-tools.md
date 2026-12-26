# Export findings and compare reports

`scout-report` (or `python -m ScoutSuite.report_tools`) works on saved reports, offline. It needs no credentials.
Input is the results file of a report: `scoutsuite-results/scoutsuite_results_*.js` or `.db`.

**The output contains account IDs, ARNs and resource names. Treat it as confidentially as the report.** It is written only
to the file you name or to standard output, and an existing file is kept unless you pass `--force`.

## Export

```
scout-report export RESULTS --format csv --output findings.csv
```

| Format | Use |
|---|---|
| `jsonl` (default) | One JSON object per line, original values |
| `csv` | Spreadsheets. A value that starts like a formula gets a leading `'`, because resource names are untrusted |
| `sarif` | SARIF 2.1.0. Resources are logical locations; GitHub code scanning needs a file location and will not show them |
| `ocsf` | OCSF 1.3.0 Compliance Finding events (class 2003, cloud profile) for a SIEM |

Each row has a `status`:

- `flagged`: a finding.
- `unknown`: the evidence for this resource could not be read. Not a pass.
- `not_assessed`: the rule is incomplete and no single resource can be named. Not a pass.
- `excepted`: hidden by an exceptions file. Reports made before this version do not record this.

`resource_key` names an element of a list by its content. It is empty for other rows. The position in `resource_path` can change from scan to scan, the key does not.
SARIF carries it in the fingerprint `scoutsuiteFinding/v2`; `v1` is unchanged.

`--flagged-only` leaves the last three out. SARIF marks unknown rows as `open`, and OCSF gives them compliance status Unknown.

For drafts in Piarun Security Report there are two other commands; see [security-report-integration.md](security-report-integration.md).

## Compare

```
scout-report compare BEFORE AFTER --output comparison.json
```

Both reports must cover the same provider and account. The summary is printed; `--output` writes every item as JSON.

| Change | Meaning |
|---|---|
| `new` | Flagged now, and the earlier report did look and did not flag it |
| `first_assessed` | Flagged now, but the earlier report could not have shown it |
| `changed` | Flagged in both, with another level, confidence or verification |
| `no_longer_assessable` | Flagged before; the later report cannot tell. **Not a fix** |
| `now_excepted` | Hidden by an exception |
| `resolved` | No longer flagged, and the later report did look |
| `unchanged` | Flagged in both |

"Did look" means that the rule ran, the Region was scanned, the evidence for the resource is known, and the service was
collected without a gap in that Region. `reason` names the first condition that failed.

`--fail-on-new` exits with 1 when there are `new` or `first_assessed` findings. Errors exit with 2.

A different scanner version, ruleset or rule engine can change results without any change in the account; the summary warns about it.
[Rule engine](rule-engine.md) says what differs between the engines. A
resource that was deleted and created again under the same name counts as the same resource.
