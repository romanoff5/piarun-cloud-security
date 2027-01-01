# Reports and evidence

[Home](Home.md) | [CLI reference](CLI-Reference.md) | [AWS examples](AWS-Assessment-Examples.md)

## Output and safe storage

A scan writes an HTML report and supporting evidence. The default directory is scoutsuite-report. Example for --report-dir reports/audit --report-name audit with default JSON format:

```text
reports/audit/
  audit.html
  scoutsuite-results/
    scoutsuite_results_audit.js
    ... supporting files ...
  ... viewer assets ...
```

The .js file is a structured results payload, not a standalone JSON document. SQLite mode uses a .db results file. Keep the whole directory together; assets and evidence are required to view or replay the report. Names can vary with timestamp and provider defaults.

Reports contain sensitive identifiers, policies, configuration, contact details and potentially sensitive metadata. Use access-controlled encrypted storage, secure transfer and an agreed retention period. Do not commit reports to source control or upload them to public issue trackers. Redaction is not a guarantee that every sensitive value is removed.

## Review workflow

1. Confirm provider, account, scope, scanner version and scan time.
2. Inspect Execution Details for failed collectors, denied actions and incomplete evidence.
3. Review findings by service and resource, examining the actual observed settings.
4. Validate risk in business context and record remediation, exceptions and evidence.
5. Preserve the original report; use a new scan for remediation validation.

| Evidence status | Interpretation |
|---|---|
| flagged | Rule identified a condition requiring review |
| unknown | Required resource evidence could not be established |
| not_assessed | Rule lacks sufficient evidence or identifiable resource |
| excepted | Finding excluded by an exception, not necessarily remediated |
| secure / not applicable | Interpret within the assessed rule and scope only |

The scanner's danger, warning and review levels are provisional. A clean dashboard or exit 0 does not prove that the account is secure. Benchmark mappings are review evidence, not certification. Use --strict-completeness for automation that must reject incomplete evidence.

## Offline analysis and exceptions

Work on a copy of the complete report directory. Example:

```bash
scout aws --local --report-dir reports/replay-copy --report-name audit --no-browser --strict-completeness
```

Local mode skips cloud collection and may overwrite results. It cannot supply evidence that was never collected. Apply an approved exception file using --exceptions FILE; use the format supported by the installed version. Record the owner, rationale, scope, expiry and review decision separately. Do not use exceptions to conceal denied reads or treat an unassessed resource as secure. Rule changes can affect exception matching; verify after upgrades.

## JSON and SQLite

JSON is the default and supports offline HTML viewing without a server. SQLite and serving are currently experimental. Keep any local server on loopback; do not expose it to a network or treat it as a multi-user web service. Consult installed help for serving options and use the same report directory/name as the saved database. Large-report support is evolving; do not assume an unlimited supported size.

## Export findings

Use the saved results file, not the HTML page:

```bash
scout-report export reports/audit/scoutsuite-results/scoutsuite_results_audit.js --format csv --output findings.csv
scout-report export reports/audit/scoutsuite-results/scoutsuite_results_audit.js --format jsonl --output findings.jsonl
scout-report export reports/audit/scoutsuite-results/scoutsuite_results_audit.js --format sarif --output findings.sarif
scout-report export reports/audit/scoutsuite-results/scoutsuite_results_audit.js --format ocsf --output findings-ocsf.jsonl
```

| Format | Intended use |
|---|---|
| CSV | Manual triage and spreadsheets |
| JSON Lines | Automation and data pipelines |
| SARIF | Structured findings exchange; cloud resource locations are logical, not source-code lines |
| OCSF | Security analytics/SIEM ingestion; validate receiver compatibility |

Export is offline and requires no cloud credentials. By default it includes unknown, not_assessed and excepted rows; --flagged-only removes these and is not suitable for completeness reporting. Existing export files are protected unless --force is used. See [report tools](../report-tools.md) for fingerprints and format details.

## Compare two assessments

```bash
scout-report compare BEFORE_RESULTS AFTER_RESULTS --output comparison.json --fail-on-new
```

Replace placeholders with .js or .db paths for the same provider/account. Preserve scope and scanner/ruleset version where possible.

| Change | Interpretation |
|---|---|
| new | Newly flagged where earlier evidence was sufficient |
| first_assessed | Flagged now; earlier assessment could not establish it |
| changed | Existing finding changed in level, confidence or verification |
| no_longer_assessable | Evidence lost or unavailable; not remediation |
| now_excepted | Now excluded by exception |
| resolved | No longer flagged with sufficient later evidence |
| unchanged | Finding persists |

--fail-on-new returns 1 for new or first_assessed findings. It is not a completeness gate. Check the scanner exit status and evidence independently. A version or rule change may explain differences without a configuration change.

## Piarun Security Report integration

```bash
scout-report export-security-report RESULTS --output findings.json
```

This creates an offline draft import file. Review it for sensitive data before manual upload or explicitly authorised transfer. The receiver creates drafts, not approved client-visible findings. Add business impact, severity/CVSS where applicable and validate remediation.

The separate send-security-report command uses an explicit HTTPS destination and client certificates. It is not triggered by scanning or ordinary export. See [integration guide](../security-report-integration.md) for mTLS, confirmation, size limits and retry semantics. On uncertain delivery, retry the same file to the same assessment rather than generating a new batch.

## Troubleshooting

| Symptom | Action |
|---|---|
| Blank or broken HTML | Keep assets/results together; verify format and installed viewer compatibility |
| Missing service findings | Inspect scope, denied reads and collector gaps |
| Replay differs from original | Check scanner/ruleset version, exceptions and evidence completeness |
| Export fails | Check results path, supported schema and output permissions |
| Existing output | Choose a new name; use overwrite only on disposable copies |

These instructions describe the current main interface, not future PCI-07/08 behaviour. No live cloud or installed end-to-end verification is implied.

## Report viewer examples

Approved synthetic Piarun visual regression images illustrate the navigation and review workflow. They are not freshly captured from this revision; labels and layout may differ from the installed build.

### Dashboard

![Dashboard reference](../../tests/appearance/images/dashboard-dark-1440.png)

### Finding details

![Finding details reference](../../tests/appearance/images/finding-details-dark-1440.png)

### Resource view

![Resource reference](../../tests/appearance/images/resource-dark-1440.png)

### Narrow-screen findings

![Mobile findings reference](../../tests/appearance/images/findings-dark-390.png)

For reproducible synthetic screenshots and the approved visual regression procedure, see [reference images](../design/REFERENCE_IMAGES.md). Ticket 46 adds large-report acceptance requirements; these are not a claim that the optimisation has already shipped.
