# Troubleshooting

[Home](Home.md) | [CLI reference](CLI-Reference.md) | [Reports](Reports-and-Evidence.md)

## Installation and version

Run these commands in the selected scanner environment:

```bash
python --version
python -m pip check
scout --version
scout --help
```

On Windows use Get-Command scout; on Linux use command -v scout. Confirm the executable belongs to the intended installation. Record the installed commit and dependency versions. Python 3.14 is the tested runtime for current main; consult the [installation and rollback guide](../releases/TASK14_INSTALL.md).

If an SDK import fails (including missing pkg_resources), preserve the traceback privately and check the installed dependency set. Do not blindly upgrade or downgrade global packages, edit installed SDK files or bypass dependency checks. Reinstall a known compatible committed build or report the dependency conflict. A missing provider SDK is not proof of an authentication failure.

## Authentication and scope

| Symptom | Action |
|---|---|
| AWS ExpiredToken | Renew the approved SSO/source session; include the session token with temporary keys |
| AWS wrong account | Check sts get-caller-identity using the same profile; stop on mismatch |
| Azure login failure | Verify tenant, Conditional Access, subscription and actual credential mode |
| Azure Graph 403 | Check Graph permissions and consent separately from ARM RBAC |
| GCP default credentials missing | Configure ADC, not merely gcloud CLI login |
| GCP quota project denied | Check approved quota project and serviceusage.services.use there |
| Kubernetes 401 | Verify credential expiry, context and supported authentication mechanism |
| Kubernetes 403 | Check effective RBAC for the actual identity and namespace |
| TLS or certificate failure | Verify hostname, CA and trusted network; never disable verification |

See the provider authentication guides linked from [Home](Home.md). Identity checks contact the provider and require authorisation. Do not run them as offline diagnostics.

## Incomplete collection

Use a fresh output directory and explicit approved scope. For AWS, run --preflight with the intended profile and regions. Preflight is not a full scan or a completeness guarantee. Other providers do not share that AWS-specific flag.

Inspect Execution Details, denied operations, missing evidence and selected services. Distinguish an empty inventory from an unreadable inventory. Do not add administrator permissions simply to remove errors. A disabled API or unsupported resource may require an explicit coverage limitation rather than enabling a service without approval.

For throttling, reduce --max-workers and --max-rate, narrow approved scope or retry later. These settings are not a guaranteed global quota. Do not increase permissions, disable TLS or suppress errors. For AWS CDN range download failures, --no-cdn-range-update uses bundled ranges, which may be stale.

## Exit status

See the [complete exit-code table](CLI-Reference.md). In particular, 101 indicates authentication failure, 104 can indicate collection/preflight failure, 109 report generation failure, 200 recorded execution errors and 201 strict completeness failure or inconclusive preflight. Exit 0 does not establish security or complete coverage. Capture the exit status immediately (Bash: echo $?; PowerShell: $LASTEXITCODE).

## Reports and offline analysis

- Blank HTML: retain the entire output directory, including assets and results; check browser errors locally.
- Existing output: choose a new directory/name. Use --force only on disposable copies.
- Replay failure: check the saved format, report name, schema, ruleset and exceptions. Use a copy; --local can overwrite evidence. Do not treat --local as a network sandbox.
- SQLite/server issues: check the selected database and port; keep the server bound to 127.0.0.1. Do not expose it or disable origin protections.
- Unexpected comparison: check account, scope, rule versions, exceptions and coverage. no_longer_assessable is not resolved.
- Export failure: verify the saved results path and output permissions. Export is offline; explicit Security Report transfer is networked.

## Safe diagnostic record

Record scanner commit, Python version, OS, provider, sanitised command, exit code, affected service/operation, error category and whether evidence is incomplete. Use --debug only when necessary and store output privately. Never publish raw reports, credentials, tokens, private keys, kubeconfig, customer identifiers or unreviewed logs. Reproduce with synthetic evidence where possible. Do not upload sensitive diagnostics to public GitHub issues.

For suspected credential exposure, stop the assessment, notify the credential owner and revoke or rotate the affected credentials under the incident process. Preserve evidence securely.

These are source-based diagnostic instructions, not live-tested recovery procedures.
