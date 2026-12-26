# Rule engine

Since 2026-12-26 the package `piarun` evaluates the rules of every provider. Before, the engine of Scout Suite did. **Execution Details** in the report and
`last_run.run_parameters.engine` in the results name the engine. A report that names none was made by the earlier one.

Rule IDs, rule files, own rulesets, exceptions, exit codes and the format of the report are the same. No scan needs other permissions.

## What is different

If the data is complete and has the usual form, both engines give the same findings, apart from the rules below. The exact list with reasons and sources:
[differences between both engines](pci/PCI-04/ENGINE-DIFFERENCES.md).

| You may see | Rules | Why |
|---|---|---|
| **New findings** | Google Cloud `cloudsql-instance-with-no-backups` | The earlier engine never reported a missing backup |
| **New findings** | Six AWS rules about network ACLs and subnets | One item with a missing value made the earlier engine forget all others |
| Fewer findings | 29 Kubernetes rules about containers, `rbac-dangerous-grants`, `rbac-dodgy-subjects`, `rbac-permissive-bindings` | The earlier engine reported every container or binding, whatever it was set to |
| More findings that are *incomplete* | Any | Missing or unreadable data is no longer shown as passed |

An *incomplete* finding is no pass and no new risk: the data could not be read. Exit code 201 with `--strict-completeness` can therefore appear where it did not before.

## Compare with an older report

`scout-report compare OLD NEW` warns if the engines differ. Then a finding that is `new` or `resolved` can come from the engine and not from the account. To tell them apart,
evaluate the old data again with the new engine, on a copy of the old report (AWS only):

```
scout aws --local --report-dir COPY --report-name NAME
```

and compare the result with the new report.

## Go back

`scout PROVIDER --engine inherited` uses the earlier engine; nothing has to be installed. Python programs pass `engine='inherited'` to `run` or `run_async`. With `--update` and
`--local`, all rules are evaluated again with the engine of the new run, so one report never mixes both.
