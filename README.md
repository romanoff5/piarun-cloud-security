# Piarun Cloud Security

[![Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/workflows/offline.yml/badge.svg)](https://github.com/romanoff5/piarun-cloud-security/actions/workflows/offline.yml)

Piarun Cloud Security is an open source multi-cloud security assessment tool. It reads the configuration of a cloud account through the
provider's APIs and writes an offline HTML report of risk areas for manual review. It gives a point-in-time view and does
not change the account.

It is an independent project based on [Scout Suite](https://github.com/nccgroup/ScoutSuite), which was designed by security
consultants at NCC Group. NCC Group does not maintain or endorse it. Report problems
[here](https://github.com/romanoff5/piarun-cloud-security/issues), not to Scout Suite. The Python package, the `scout` command and
parts of the report still have their Scout Suite names, so existing scripts and reports keep working. The PyPI package and
Docker Hub images named `scoutsuite` belong to Scout Suite and do not contain this code.

## What is supported

| Provider | State in this project |
|---|---|
| Amazon Web Services | Actively developed |
| Microsoft Azure, Google Cloud Platform | Kept working as in Scout Suite; SDK and rule updates are deferred |
| Alibaba Cloud, Oracle Cloud, Kubernetes, DigitalOcean | Alpha, as in Scout Suite |

Python 3.11 and 3.14 are tested on Windows and Linux.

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
- `scout-report` exports findings to CSV, JSON Lines, SARIF or OCSF, and compares two reports; see
  [report-tools.md](docs/report-tools.md).

## Develop

[CONTRIBUTING.md](CONTRIBUTING.md) describes the workflow, and [OFFLINE_VALIDATION.md](docs/modernization/OFFLINE_VALIDATION.md)
the offline tests. Current work is in [MODERNIZATION_PROGRESS.md](MODERNIZATION_PROGRESS.md) and the
[improvement plan](docs/modernization/IMPROVEMENT_PLAN_2026-12.md). General usage is documented in the
[Scout Suite wiki](https://github.com/nccgroup/ScoutSuite/wiki); parts of it do not apply here.

## License

GPL-2.0, see [LICENSE](LICENSE). Copyright of the original work remains with NCC Group and the Scout Suite contributors.
[NOTICE.md](NOTICE.md) describes the changes and the bundled third-party files.
