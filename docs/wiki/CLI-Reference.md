> **Distribution strategy update (2027-01-01):** One independent distribution replaces the former compatibility plan. AWS first; Azure and Kubernetes after acceptance. GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are deferred, unsupported in the target product. Any legacy CLI entries below describe the transitional checkout only, not a supported target contract.

# CLI reference

[Home](Home.md) | [AWS examples](AWS-Assessment-Examples.md) | [Reports](Reports-and-Evidence.md)

This reference describes the public parser in main during the architecture transition. Installed help is authoritative for the installed commit. Azure and Kubernetes replacement adapters are not assumed to be integrated. Parser availability is not proof of live support.

```text
scout PROVIDER [OPTIONS]
scout --help
scout --version
scout PROVIDER --help
scout-report --help
```

Transitional parser entries: aws, azure, gcp, kubernetes, aliyun, oci, do. AWS is the first delivery target; other entries are not evidence of independent provider acceptance. Global flags: -h/--help, -v/--version. Each provider also has -h/--help. Historical hidden compatibility switches are not public interfaces.

## Common scan options

| Flag | Value/default | Purpose |
|---|---|---|
| -f, --force | off | Permit overwriting output |
| -l, --local | off | Reanalyse saved evidence; automatically enables overwrite |
| --max-rate | integer; unset | Maximum API request rate setting |
| --debug | off | Stack traces; keep logs private |
| --quiet | off | Suppress CLI output |
| --logfile | optional path | Additional log output; specify path explicitly |
| --update | off | Reload saved data and replace in-scope data; not a fresh full baseline |
| --ruleset | optional value; default.json | Select ruleset; provide value explicitly |
| --no-browser | off | Do not automatically open report |
| --strict-completeness | off | Return 201 for incomplete/unevaluated evidence |
| --max-workers | integer; 10 | Worker limit |
| --report-dir | path; default scoutsuite-report | Output directory |
| --report-name | name; provider default | Report basename |
| --timestamp | optional value | Add timestamp to name |
| --services | one or more names; all by default | Include services |
| --list-services | off | List service names and exit; normal authentication may occur |
| --skip | one or more names | Exclude services |
| --exceptions | optional path | Apply exceptions; specify path explicitly |
| --result-format | json (default), sqlite | Saved evidence format; SQLite marked experimental |
| --serve | optional value | Local database server mode; use report directory/name to select database |
| --host | 127.0.0.1 | Server bind address; keep loopback |
| --port | integer; 8000 | Server port |

Optional-value flags are parser options, not a promise that every omitted-value form is useful. Use explicit file names for file-based options. Do not mix --local and --update for ordinary live assessment. Local mode may still require a provider authentication-mode flag to satisfy its parser, even though collection authentication is skipped. Do not pass real secrets for replay.

## AWS

| Flag | Purpose |
|---|---|
| -p, --profile NAME | Named SDK profile |
| --access-keys | Explicit key mode, mutually exclusive with profile |
| --access-key-id ID | Access key ID |
| --secret-access-key SECRET | Secret key |
| --session-token TOKEN | Temporary session token |
| -r, --regions REGION ... | Included regions |
| -xr, --exclude-regions REGION ... | Excluded regions |
| --ip-ranges FILE ... | Known IP range configuration |
| --ip-ranges-name-key KEY | Display name key; default name |
| --preflight | Live permission checks without full scan |
| --no-cdn-range-update | Use bundled range catalogue |
| --external-waf-dns | Resolve public account domains through system DNS |
| --waf-domains NAME ... | Additional DNS names; implies external WAF DNS |

Without explicit credentials, the SDK default chain is used. Do not mix profile and explicit keys. Supply both key components, and a session token for temporary credentials. Prefer profiles and temporary credentials. Preflight cannot be combined with local mode. See [authentication](AWS-Authentication.md).

## Azure (current compatibility CLI)

Select exactly one authentication mode.

| Flag | Purpose |
|---|---|
| -c, --cli | Existing Azure CLI session |
| --user-account | Legacy username/password mode |
| --user-account-browser | Browser authentication |
| -s, --service-principal | Service principal |
| --file-auth FILE | Credential file |
| -m, --msi | Managed identity |
| -u, --username USER | User identity |
| -p, --password PASSWORD | Legacy password parameter |
| --client-id ID | Principal client ID |
| --client-secret SECRET | Principal secret |
| --tenant ID | Required for service principal and user modes; not accepted with CLI/MSI/file mode |
| --subscriptions ID ... | Explicit subscription list |
| --all-subscriptions | All accessible subscriptions |

Subscription list and all-subscriptions are mutually exclusive. Prefer explicit scope and modern identity. Avoid passwords and secrets in arguments. Example: az login followed by scout azure --cli --subscriptions SUBSCRIPTION_ID. Verify the selected tenant/subscription separately.

## GCP (historical transitional interface; unsupported target)

| Flag | Purpose |
|---|---|
| -u, --user-account | Google user authentication |
| -s, --service-account KEY_FILE | Service account credential file |
| --project-id ID | Project scope |
| --folder-id ID | Folder scope |
| --organization-id ID | Organisation scope |
| --all-projects | All accessible projects |

Exactly one authentication mode is required. Select only the authorised scope. Do not assume modern federation/impersonation support merely because the SDK supports it.

## Kubernetes (current compatibility CLI)

| Flag | Purpose |
|---|---|
| -c, --cluster-provider aks/eks/gke | Managed cluster mode; selects provider-specific ruleset |
| --config-file FILE | Kubeconfig path |
| --context NAME | Context; otherwise current context |
| --do-not-persist-config | Prevent kubeconfig persistence by scanner |
| --subscription-id ID | AKS only |

Use a trusted kubeconfig and read-only identity. Example: scout kubernetes --config-file audit-kubeconfig --context audit --do-not-persist-config. The persistence flag does not control every external credential plugin.

## Alibaba Cloud (aliyun), Oracle Cloud (oci), DigitalOcean (do) — historical transitional interfaces

| Provider | Flag | Purpose |
|---|---|---|
| aliyun | --access-keys | Required authentication mode |
| aliyun | -k, --access-key-id ID | Access key ID |
| aliyun | -s, --access-key-secret SECRET | Access key secret |
| oci | -p, --profile NAME | OCI profile |
| do | -t, --token TOKEN | DigitalOcean token |
| do | --access_key ID | Spaces key ID |
| do | --access_secret SECRET | Spaces secret |

Spaces key and secret must be supplied together. These are compatibility providers; avoid exposing credentials through command arguments. Consult installed help and provider documentation before use.

## Scanner exit codes

| Code | Meaning in current main |
|---|---|
| 0 | Run completed; not proof of completeness |
| 2 | Argument parser error |
| 101 | Authentication failure |
| 102 | Provider initialisation failure |
| 103 | Report initialisation failure |
| 104 | Collection, local data loading or preflight failure |
| 105 | Preprocessing failure |
| 106 | Rule evaluation failure |
| 107 | Display filter failure |
| 108 | Postprocessing failure |
| 109 | Report generation failure |
| 130 | Interrupted |
| 200 | Recorded execution errors |
| 201 | Strict completeness failure or inconclusive/denied preflight |

A process or dependency can fail outside these handled paths. Inspect output and evidence rather than treating an exit code as a finding severity.

## Report commands

```text
scout-report export RESULTS [--format jsonl|csv|sarif|ocsf] [--output FILE] [--flagged-only] [--force]
scout-report compare BEFORE AFTER [--output FILE] [--fail-on-new] [--force]
scout-report export-security-report RESULTS --output FILE
scout-report send-security-report FILE --origin HTTPS_ORIGIN --assessment-id ID --client-cert CERT --client-key KEY
```

Export defaults to JSON Lines and stdout. Compare prints a summary and optionally writes full JSON. --fail-on-new returns 1 for new or first-assessed findings; processing errors return 2. Security Report transfer is explicitly networked; see the [integration guide](../security-report-integration.md) for all transfer options, confirmation, certificate handling and distinct exit codes. Run subcommand --help for the installed integration interface.

Sources: [scan parser](../../ScoutSuite/core/cli_parser.py), [scan entry point](../../ScoutSuite/__main__.py), [report parser](../../ScoutSuite/report_tools.py). Update this reference when CLI contracts change.
