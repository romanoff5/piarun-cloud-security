# T48-09 — Update `install-fork.ps1`, `select-scanner.ps1` & rollback checks

- **Unique ID:** `T48-09` · **Model tier:** Qwen 35B · **Ready now:** No
- **Objective:** Update the side-by-side Windows installation, selection, and rollback PowerShell scripts for the AWS-only artifact name, locked constraints, and entry-point verification while preserving rollback to prior validated installs.
- **Dependencies:** [T48-06](06-packaging-cutover.md), [T48-08](08-ci-packaging-verification.md), [ticket 47](../../pci-01r/issues/47-scan-application.md), `.scratch/pci-08/container-installer-spec.md`.
- **Files to inspect:** `scripts/install-fork.ps1`, `scripts/select-scanner.ps1`, `scripts/invoke-selected-scout.ps1`, `.github/workflows/offline.yml` (PowerShell validation step lines ~118–160).
- **Expected changes:** Update distribution name, version check, AWS-only constraints path, and executable hash check per `OD-48-1`. Preserve fail-closed hash mismatch rejection and side-by-side rollback selection for previously installed `ScoutSuite` venvs (`romanoff5/ScoutSuite` and prior `romanoff5/piarun-cloud-security` installs). Update the corresponding PowerShell smoke step in `.github/workflows/offline.yml`.
- **Prohibited changes:** Do not overwrite or delete the owner's stable scanner installation. Do not skip executable hash verification or bypass `-FromOrigin` remote checks.
- **Implementation guidance:** Make minimal targeted edits matching existing strict PowerShell style (`Set-StrictMode -Version Latest`, `$ErrorActionPreference = 'Stop'`). Test solely inside a temporary `$ToolkitRoot` directory.
- **Targeted test commands:** PowerShell parser check (`[System.Management.Automation.Language.Parser]::ParseFile`) on all three scripts, plus synthetic temp-root install/select/tamper/rollback test mirroring `.github/workflows/offline.yml`; `git diff --check`.
- **Positive & negative acceptance tests:** Positive: selects newest AWS-only install, pins by `-GitSha`, rolls back cleanly to prior validated install (including legacy stable mode). Negative: modified executable triggers rejection before invocation; wrong remote URL or mismatched wheel SHA-256 aborts installation.
- **Rollback procedure:** Revert the commit updating `scripts/*.ps1` and workflow PowerShell check; existing side-by-side venvs remain untouched.
- **Definition of done:** All three scripts parse cleanly, temp-root selection/tamper/rollback tests pass (locally on Windows and in CI), and stable install is untouched.
- **Expected output & evidence:** Commit SHA, parser/smoke output, CI run ID confirming Windows PowerShell validation passed.
