# Piarun Cloud Security

[![Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/workflows/offline.yml/badge.svg)](https://github.com/romanoff5/piarun-cloud-security/actions/workflows/offline.yml)

Piarun Cloud Security is an open source cloud security assessment tool with AWS as its current delivery priority. It reads the configuration of a cloud account through the
provider's APIs and writes an offline HTML report of risk areas for manual review. It gives a point-in-time view and does
not change the account.

## Quick start

Requirements: Git and Python 3.14 (tested on Windows and Linux). Python 3.11–3.13 are accepted by the package but are not currently tested.
Install AWS CLI v2 separately if you use AWS IAM Identity Center or want to verify the caller identity.
There are currently no published releases; install from this repository, not the upstream Scout Suite package on PyPI.

**Linux / macOS (macOS is not part of the tested matrix):**

```bash
git clone https://github.com/romanoff5/piarun-cloud-security.git
cd piarun-cloud-security
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install .
scout --help
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/romanoff5/piarun-cloud-security.git
cd piarun-cloud-security
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\scout.exe --help
```

On Windows, use the full executable path shown above in subsequent examples if the environment is not activated.
For side-by-side installation and rollback on Windows, see [installation guide](docs/releases/TASK14_INSTALL.md).

## First AWS assessment

1. Obtain authorisation for the target account and scope.
2. Ask the account administrator to attach both policies from the [AWS least-privilege policy guide](docs/aws-policy/README.md) to the scanning role.
3. Configure an AWS profile using one of the authentication methods below.
4. Verify the account and role, check permissions, then scan.

```bash
aws sts get-caller-identity --profile audit
scout aws --profile audit --preflight --regions eu-central-1
scout aws --profile audit --regions eu-central-1 --report-dir reports --report-name aws-audit
```

Open the generated HTML report. By default the scanner opens it in your browser.
Preflight makes live AWS API calls and checks only operations that can be tested without existing resource identifiers.
A successful preflight is not proof of complete coverage. Inspect **Execution Details** after the scan.

## AWS authentication

The scanner accepts a named AWS profile, explicit access keys or the default boto3 credential chain, in that order.
Prefer temporary credentials and dedicated assessment roles over long-lived IAM user keys.

### IAM Identity Center (SSO)

Configure a profile with AWS CLI v2, selecting the authorised account and permission set:

```bash
aws configure sso --profile audit
aws sso login --profile audit
aws sts get-caller-identity --profile audit
scout aws --profile audit
```

### Cross-account assessment with STS AssumeRole

The target account administrator creates a dedicated assessment role with the scanner's read permissions and a trust policy
allowing the authorised source principal to assume it. The source principal needs the applicable permission to call
`sts:AssumeRole` on that role. Trust and permissions are separate; neither should grant unrestricted access.

Example AWS shared configuration (`~/.aws/config` on Linux/macOS, `%USERPROFILE%\.aws\config` on Windows):

```ini
[profile client-audit]
role_arn = arn:aws:iam::111122223333:role/PiarunAuditRole
source_profile = audit
region = eu-central-1
```

```bash
aws sts get-caller-identity --profile client-audit
scout aws --profile client-audit --preflight --regions eu-central-1
scout aws --profile client-audit --regions eu-central-1
```

For third-party access, use a customer-specific external ID where appropriate (`external_id` in the role profile),
restrict the trusted principal, and account for SCPs, permission boundaries and session policies.
The account ID above is illustrative. Never use a real customer identifier in public examples.

### Other credential sources

| Method | Scanner invocation |
|---|---|
| Temporary STS credentials supplied securely to the process | `scout aws` with `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` set |
| IAM user credentials in a named shared profile (legacy) | `scout aws --profile audit` |
| External credential broker | `scout aws --profile audit` with an SDK-compatible `credential_process` profile |
| EC2 instance role, ECS task role or web identity | `scout aws` in the appropriately configured workload environment |
| Explicit access keys (not recommended) | `--access-keys --access-key-id ID --secret-access-key SECRET`, plus `--session-token TOKEN` for temporary credentials |

The SSO, role-profile, broker and workload routes are resolved by boto3/botocore rather than a separate scanner login implementation.
Their availability depends on the installed SDK, environment and AWS configuration; not every route has been independently live-tested.
Do not paste credentials into shell history, command arguments, reports or issue trackers. Prefer a named profile or secure process-scoped injection.
Verify the effective account before scanning and renew expired sessions through the original identity provider.

## Common commands and options

```bash
scout --version
scout aws --help
scout aws --profile audit --list-services
scout aws --profile audit --services iam s3 --regions eu-central-1 --no-browser
scout aws --profile audit --strict-completeness --report-dir reports --report-name audit-strict
```

| Option | Purpose |
|---|---|
| `--profile NAME` | Select an AWS named profile |
| `--regions REGION ...` / `--exclude-regions REGION ...` | Restrict AWS regional scope; default is all regions |
| `--services SERVICE ...` / `--skip SERVICE ...` | Include or exclude services |
| `--preflight` | AWS permission checks without a full scan |
| `--report-dir PATH` / `--report-name NAME` | Choose output location and name |
| `--no-browser` | Do not automatically open the report |
| `--strict-completeness` | Return exit code 201 for incomplete or unevaluated evidence |
| `--ruleset FILE` / `--exceptions FILE` | Select analysis rules and documented exceptions |
| `--max-workers N` / `--max-rate N` | Control concurrency and API request rate |
| `--no-cdn-range-update` | Use bundled AWS CDN/WAF ranges rather than downloading current ranges |
| `--local` | Reanalyse saved data; may overwrite existing results, so work on a copy |
| `--force` | Overwrite existing output; use deliberately |

The default AWS scan may download public CDN/WAF range data. External WAF DNS lookups are opt-in
(`--external-waf-dns` or `--waf-domains`) and send domain names to the system resolver.
Do not enable them without the account owner's agreement.

## Other providers

The current development checkout temporarily retains legacy commands during migration. The target product is a single independent distribution: AWS first, then Azure and Kubernetes after their acceptance gates. GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are planned and will not be supported in that distribution.
Azure and Kubernetes replacement implementations are under separate development and are not accepted as part of the independent distribution. See the [provider documentation](docs/wiki/Home.md) for planning and transitional interfaces.

## Report viewer preview

![AWS dashboard reference](tests/appearance/images/dashboard-dark-1440.png)

These approved synthetic Piarun visual regression images illustrate the report interface, not a fresh capture of the current commit. See [report viewer examples](docs/wiki/Reports-and-Evidence.md) for findings and resource views.

## Read and export results

- A finding marked *incomplete* or *unknown* is not a pass. **Execution Details** lists denied actions and failed collectors.
- Exit code 0 alone does not establish completeness. Mapped benchmark controls support review, not compliance certification.
- Reports contain confidential account IDs, resource names, ARNs, policies and contact details. Keep them private.
- JSON is the default report format. SQLite and local serving options are described by provider help; keep the server on loopback.
- Since 2026-12-26 the new rule engine can produce different findings from older versions; see [rule engine](docs/rule-engine.md).

Export or compare saved results without cloud credentials:

```bash
scout-report export RESULTS --format csv --output findings.csv
scout-report compare BEFORE AFTER --output comparison.json
```

Replace the uppercase placeholders with paths to the saved results files (.js or .db).
See [report tools](docs/report-tools.md) for CSV, JSON Lines, SARIF and OCSF, and
[Piarun Security Report integration](docs/security-report-integration.md) for optional finding transfer.

## Documentation

- [User documentation](docs/wiki/Home.md)
- [AWS authentication guide](docs/wiki/AWS-Authentication.md)
- [AWS permissions and cross-account trust guide](docs/wiki/AWS-Permissions.md)

- [AWS permissions and preflight](docs/aws-policy/README.md)
- [Installation and rollback](docs/releases/TASK14_INSTALL.md)
- [Report export and comparison](docs/report-tools.md)
- [User documentation and Wiki plan](docs/wiki-plan.md)

## Architecture transition and provider support

Piarun Cloud Security is undergoing a staged transition from its Scout Suite heritage to a fully independent implementation.
The project develops its own assessment engine, provider adapters, security rules, reporting and scan orchestration.
AWS, Azure and Kubernetes are the current delivery priorities; the remaining providers are deferred and unsupported in the target distribution.

| Provider | Current implementation and delivery status |
|---|---|
| Amazon Web Services | Independently developed replacement collectors and rules in the main development line; shared reporting, orchestration and artifact acceptance are still in progress |
| Microsoft Azure | Independently developed replacement adapter and rules in isolated development; transitional checkout may retain legacy interfaces; no compatibility distribution is planned |
| Kubernetes | Independently developed KSPM replacement in isolated development; integration and formal acceptance are pending |
| Google Cloud Platform | Planned independent implementation; not supported in the target distribution |
| Alibaba Cloud, Oracle Cloud, DigitalOcean | Planned independent implementations; not supported in the target distribution |

The target architecture has no Scout Suite runtime or upstream update dependency. During the transition, shared legacy components,
compatibility paths, technical package names and applicable attribution remain. Independently authored components do not establish
independence of an entire installed distribution. Artifact-specific acceptance and provenance checks are required before making that claim.
See the [PCI Programme Charter](.scratch/pci-programme/spec.md) and [development progress](MODERNIZATION_PROGRESS.md).

## Develop

[CONTRIBUTING.md](CONTRIBUTING.md) describes the workflow, and [OFFLINE_VALIDATION.md](docs/modernization/OFFLINE_VALIDATION.md)
the offline tests. Current work is in [MODERNIZATION_PROGRESS.md](MODERNIZATION_PROGRESS.md) and the
[improvement plan](docs/modernization/IMPROVEMENT_PLAN_2026-12.md). Report problems in the
[issue tracker](https://github.com/romanoff5/piarun-cloud-security/issues).

## Attribution and license

Piarun Cloud Security is an independently maintained project originating from [Scout Suite](https://github.com/nccgroup/ScoutSuite), which was designed by
security consultants at NCC Group. It is progressively replacing inherited implementation with independently authored components. Copyright of the original work remains with NCC Group and the Scout Suite contributors. NCC Group does
not maintain or endorse this project.

Both are licensed under GPL-2.0, see [LICENSE](LICENSE). [NOTICE.md](NOTICE.md) describes the changes, the bundled third-party files and
why some technical names, such as the `ScoutSuite` package and the `scout` command, stay. The PyPI package and Docker Hub images named
`scoutsuite` belong to Scout Suite and do not contain this code.
