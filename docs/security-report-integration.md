# Findings for Piarun Security Report

`scout-report` writes the findings of a saved report to a file for Piarun Security Report, and sends such a file if you ask for it. The format is
[integration contract v1](../.scratch/cloud-report-integration/contract-v1.md) with its [schema](../.scratch/cloud-report-integration/schema-v1.json).
The receiver makes **drafts** in the assessment that you name. It approves and publishes nothing.

**State: the joint test of both products passed on 2026-12-26**, with synthetic results on one computer. A real installation needs a Security Report from that day or later, its own certificates,
and the permission for each account and assessment there. A Google Cloud file was not sent in that test. [Results](../.scratch/cloud-report-integration/sender-handover.md#joint-test-2026-12-26).

**The file has account IDs, resource names and configuration. Treat it as confidentially as the report.** Nothing is ever sent by a scan or an export.

## 1. Write the file, offline

Windows:

```powershell
scout-report export-security-report scoutsuite-report\scoutsuite-results\scoutsuite_results_NAME.js --output findings.json
```

Linux:

```sh
scout-report export-security-report scoutsuite-report/scoutsuite-results/scoutsuite_results_NAME.js --output findings.json
```

- Input is the `.js` or `.db` file of a report. Reports without `report_schema_version` are refused; scan again.
- Only numbers are shown: findings, resources, rules without a finding, unknown items and completeness.
- An existing file stays, unless you pass `--force`. **Each export is a new batch with a new batch ID**, also from the same report.
- On Linux the file has mode 0600. On Windows only the owner, administrators and the system have access; the folder must be on a volume with NTFS. A copy gets the
  permissions of its new folder. A link is never written through or replaced.
- You can upload the file in Security Report by hand instead of sending it.

## 2. Send it

Windows:

```powershell
scout-report send-security-report findings.json --origin https://HOST:PORT --assessment-id ID --client-cert client.crt --client-key client.key --ca-file ca.crt
```

Linux:

```sh
scout-report send-security-report findings.json --origin https://HOST:PORT --assessment-id ID \
  --client-cert client.crt --client-key client.key --ca-file ca.crt
```

The command checks the file, shows destination, assessment, account and numbers, and asks you to type the assessment ID. It then sends exactly the bytes that it has checked, once.

| Option | Meaning |
|---|---|
| `--origin` | `https://HOST` or `https://HOST:PORT` of the integration service, without a path. There is no default |
| `--ca-file` | Certificate authority of the server, if it is a private one. Then only this one is trusted. Without it, those of the system |
| `--client-key` | An encrypted key is allowed; the password is asked for and is never an option |
| `--send-without-asking` | For automation. It never asks, so the key must have no password |

There is no option to turn off a check of TLS, and no redirect, proxy, cookie or `http://` address is used.

| Exit code | Meaning | What to do |
|---|---|---|
| 0 | Imported, or imported before | |
| 2 | Nothing was sent, or the file is wrong | Read the message |
| 3 | The server refused the file and imported nothing | Read the code. After `rate_limited` or `unavailable`, send the same file later |
| 4 | **Nobody knows** whether it was imported, for example after a timeout | Send **the same file** to **the same assessment** again. If it happens at once and every time, check whether the client certificate is expired or revoked |

A second transfer of the same file is safe: its batch ID is the idempotency key, and the receiver answers with its first receipt. Do not export again for that, because a new
file is a new batch. The receiver then keeps existing findings and counts them, but it has no memory of the first attempt under this ID.

## Certificates

The operator issues, rotates and revokes certificates. This product makes none.

- Use a certificate authority only for these clients, with the purpose `clientAuth`, a short life, and one certificate for each machine.
- Keep the key where only the sending user can read it. Linux refuses a key that others can read (`chmod 600`). On Windows this is not checked:

```powershell
icacls client.key /inheritance:r /grant:r "${env:USERNAME}:R"
```

- To rotate, let the receiver accept the old and the new certificate for a short time, and then revoke the old one. After a loss, revoke at once.
- Never send the private key to anybody, and never put it or an exported file into a repository.

## What is in the file

| Field | From the report |
|---|---|
| `scan_id` | SHA-256 of the results file. The `.js` and the `.db` file of one scan therefore differ |
| `completed_at` | Time of the report in UTC, `null` if it has none. A time without a zone fails the export |
| `external_id` | SHA-256 of provider, account and rule: the same in every scan of the account |
| `title`, `description`, `remediation` | Description, rationale and remediation of the rule, unchanged. **Some rules have HTML tags in them.** Security Report makes plain lists and lines of them in the draft, and keeps the text that was sent in its import record |
| `impact` | Always `null`. The rules do not state it |
| `classification` | Benchmark controls that the rule names, one in each line. "candidate" means that the rule gives evidence for the control. It proves no compliance |
| `references` | Addresses with `https://`. Others are left out, and their number is shown |
| `resource_id` | ARN, ID or name from the provider. The path in the report, if the resource is a part of another one, if two resources have the same name, or for a setting of the account or Region |
| `observed` | Name, path in the report, flagged settings with single values, and the recorded evidence. Lists and objects stay in the report |

**A draft is not ready for a report.** Before the export of a report, somebody has to add the impact, the CVSS score (not for Informational), and a classification if the rule has none, and to select
"Include in report" and "Client-visible". A finding without both is not in the report. Security Report does not show `observed` on the page of the finding, so keep this file for that work.

**Risk is provisional.** The receiver makes High of `danger`, Medium of `warning` and Informational of `review`. The scanner knows the configuration and not what it means for the
business, so a person has to judge every draft.

**Incomplete scan.** `complete` is `false` as soon as something could not be read or judged. `gaps` says where: `assessment` stands for the whole account, `unspecified` for a Region
that the report does not name. A gap with a rule belongs to this rule only. A missing finding, also an empty file, does not prove that all is well. Rules that are not findings are counted
once, by the first of these that applies: flagged without an identifier, excepted, review, unknown, secure, not applicable.

**Secrets** such as keys, tokens, passwords and signed addresses are replaced by `[redacted]`, and access key IDs of AWS as well. If an identifier looks like one, the export fails. No list of
such forms is complete, so look at the file before you send it.

**Limits** of the contract are 25 MiB, 1,000 findings and 10,000 flagged resources in all. A larger scan fails with a message. It is never cut; export smaller scans, for example by service.
