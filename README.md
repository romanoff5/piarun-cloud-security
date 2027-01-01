# Piarun Cloud Security

[![Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/workflows/offline.yml/badge.svg)](https://github.com/romanoff5/piarun-cloud-security/actions/workflows/offline.yml)

Piarun Cloud Security is an open source multi-cloud security assessment tool. It reads the configuration of a cloud account through the
provider's APIs and writes an offline HTML report of risk areas for manual review. It gives a point-in-time view and does
not change the account.

## Architecture transition and provider support

Piarun Cloud Security is undergoing a staged transition from its Scout Suite heritage to a fully independent implementation.
The project develops its own assessment engine, provider adapters, security rules, reporting and scan orchestration.
AWS, Azure and Kubernetes are the current delivery priorities; modernisation of the remaining providers is deferred, not discontinued.

| Provider | Current implementation and delivery status |
|---|---|
| Amazon Web Services | Independently developed replacement collectors and rules in the main development line; shared reporting, orchestration and artifact acceptance are still in progress |
| Microsoft Azure | Independently developed replacement adapter and rules in isolated development; the existing compatibility implementation remains available pending integration and artifact acceptance |
| Kubernetes | Independently developed KSPM replacement in isolated development; integration and formal acceptance are pending |
| Google Cloud Platform | Scout Suite-derived compatibility implementation; independent modernisation deferred |
| Alibaba Cloud, Oracle Cloud, DigitalOcean | Scout Suite-derived alpha compatibility implementations; independent modernisation deferred |

The target architecture has no Scout Suite runtime or upstream update dependency. During the transition, shared legacy components,
compatibility paths, technical package names and applicable attribution remain. Independently authored components do not establish
independence of an entire installed distribution. Artifact-specific acceptance and provenance checks are required before making that claim.
See the [PCI Programme Charter](.scratch/pci-programme/spec.md) and [development progress](MODERNIZATION_PROGRESS.md).

Python 3.14 is tested on Windows and Linux. Python 3.11 to 3.13 are accepted, but not tested any more.

## Install

There are no releases. Install from a checkout into its own virtual environment:

```
git clone https://github.com/romanoff5/piarun-cloud-security
cd piarun-cloud-security
python -m venv venv
venv/bin/python -m pip install .
```

On Windows the interpreter is `venv\Scripts\python`. `scripts/install-fork.ps1` installs the committed `main` next to
an existing scanner, with rollback; see [TASK14_INSTALL.md](docs/releases/TASK14_INSTALL.md).

## Scan an AWS account

1. Attach the [read-only policy](docs/aws-policy/README.md) to the role that the scan uses.
2. Check the role first: `scout aws --profile NAME --preflight`.
3. Scan: `scout aws --profile NAME`. Add `--regions` or `--services` to narrow it.

Only scan accounts that you are authorized to assess. `scout --help` and `scout aws --help` list every option.

**The report is confidential.** It contains account IDs, resource names, ARNs, policies and contact details.

## Read the result

- A finding marked *incomplete* or *unknown* means that the data could not be read. It is not a pass. **Execution Details**
  in the report lists denied actions and failed collectors. `--strict-completeness` turns such gaps into exit code 201.
- Mapped benchmark controls are evidence for a review, not proof of compliance.
- Since 2026-12-26 a new engine evaluates the rules. Compared with older reports, some findings differ although the account is the same;
  see [rule-engine.md](docs/rule-engine.md).
- `scout-report` exports findings to CSV, JSON Lines, SARIF or OCSF, and compares two reports; see
  [report-tools.md](docs/report-tools.md). It also writes and, only when asked, sends findings for Piarun Security Report; see
  [security-report-integration.md](docs/security-report-integration.md).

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
