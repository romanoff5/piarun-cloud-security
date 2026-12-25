# Install from `main` and read-only acceptance

Requires Windows 11, PowerShell 7, Git and Python 3.14 (`py -3.14`; 3.11 until 2026-12-25). There are no release candidates or GitHub releases any more (removed 2026-11-03 at the owner's request): every install is built from the committed local `main` of this checkout (no push needed; pushes are batched), or with `-FromOrigin` from the commit that `origin/main` of `romanoff5/piarun-cloud-security` points to at install time. Each commit installs side by side into `.venv-scout-fork-main-<first 12 SHA characters>`; Stable .venv-scout untouched, and RC environments stay selectable for rollback, and so do installs made while the repository was `romanoff5/ScoutSuite`.

## Install the current main

```powershell
$toolkit = Join-Path $HOME 'Documents\SecurityTools\aws-audit-newclient-starter'
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-fork.ps1 -ToolkitRoot $toolkit
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\invoke-selected-scout.ps1 -ToolkitRoot $toolkit aws --help
```

The installer confirms that `origin` is `romanoff5/piarun-cloud-security` and builds a wheel with the pinned build frontend from `git archive` of the local `main` commit (tracked files only; uncommitted edits never enter the build, and it warns when any exist). With `-FromOrigin` it instead fetches `main` and requires the fetched SHA to equal `git ls-remote origin refs/heads/main`. It then installs the wheel with `constraints/combined-py314.txt`, runs `pip check`, checks the installed version and `scout --help` / `scout aws --help`, writes `fork-install.json` (channel `local-main` or `origin/main`, commit, wheel, constraints and `scout.exe` SHA256) and selects the new install as `Fork`. Pass `-NoSelect` to keep the current selection. Rerunning on an unchanged commit only reselects the existing install. A failed install removes only its own new directory.

The installer does not wait for GitHub CI. Run the local offline gates before committing to `main`; GitHub CI runs only after a batched push.

## Rollback

```powershell
# Newest main install, or a specific earlier commit (7–40 hex characters):
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\select-scanner.ps1 -Mode Fork -ToolkitRoot $toolkit
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\select-scanner.ps1 -Mode Fork -GitSha 1a2b3c4 -ToolkitRoot $toolkit
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\select-scanner.ps1 -Mode ForkRc9 -ToolkitRoot $toolkit
```

| Mode | Environment | Note |
| --- | --- | --- |
| `Fork` | `.venv-scout-fork-main-<sha12>` | main build; newest by default, `-GitSha` pins one |
| `ForkRc9` | `.venv-scout-fork-rc9` | Last published RC; records Redshift/ElastiCache VPC-only answers as incomplete (fixed later) |
| `ForkRc8` | `.venv-scout-fork-rc8` | Stores raw EC2 user data and Lambda environment values, no Secrets Manager or ALB WAF rules |
| `ForkRc7` | `.venv-scout-fork-rc7` | Security Hub not-subscribed and IAM-limited Macie disabled states stay UNKNOWN |
| `ForkRc6` | `.venv-scout-fork-rc6` | Misses S3 backup gap findings in Regions without AWS Backup; comparison only |
| `ForkRc5` | `.venv-scout-fork-rc5` | Known RDS defect; historical use only |
| `ForkRc4` | `.venv-scout-fork-rc4` | Prior candidate |
| `ForkRc3` | `.venv-scout-fork-rc3` | Earlier candidate |
| `ForkRc2` | `.venv-scout-fork-rc2` | Earlier candidate |
| `ForkRc1` | `.venv-scout-fork` | RC1/hotfix |
| `Stable` | `.venv-scout` | Unmodified stable |

A selection file written before this change (`"schema": 1, "mode": "fork"`) still launches RC9. The selector does not change any external launcher hardcoded to an executable; the selected invoker checks provenance, the selected commit and the executable hash before startup. Old `.venv-scout-fork-main-*` directories are never removed automatically; delete ones you no longer need by hand.

## Authorized read-only AWS scan

CI and the installer never contact AWS. Run only authorized read-only AWS assessments: confirm written authorization, account and Region explicitly. Example:

```powershell
aws sts get-caller-identity --profile PROFILE
$report = Join-Path $toolkit 'reports\scout-fork\main-manual'
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\invoke-selected-scout.ps1 -ToolkitRoot $toolkit aws --profile PROFILE --regions REGION --no-browser --report-dir $report --report-name fork-aws
```

Optional, only with the account owner's agreement that the domain names may be sent to the local DNS resolver: add `--external-waf-dns` (ACM certificate names) and/or `--waf-domains <names>` to list what fronts each public domain. Air-gapped runs add `--no-cdn-range-update`.

Record the installed commit (`fork-install.json`), exit code, collector issue identities, incomplete/UNKNOWN status, service coverage, new and lost rule-resource findings versus the previous scan, the start-up CDN range source per provider (live or bundled), and report consistency via `tools/audit_scan_evidence.py --fail-on-discrepancy`. Exit 0 does not establish completeness; `--strict-completeness` optionally returns 201 when evidence is incomplete. Never publish raw evidence to GitHub.
