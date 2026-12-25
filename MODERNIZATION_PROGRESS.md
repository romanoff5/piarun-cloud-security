# Progress

This log starts with the independent repository `romanoff5/piarun-cloud-security`. The log and release notes of the former fork are not
published, because they described scans of real accounts. The Git history and the specifications in `docs/modernization` remain.
Older documents may still name the former repository, its branch `master`, or commit IDs that no longer exist.

## Independent repository (2026-12-25)

- Before: a fork of `nccgroup/ScoutSuite` with the default branch `master`. After: a standalone repository with the default branch `main` and
  the product name Piarun Cloud Security. The Python package, the `scout` commands, configuration keys, rule IDs and report paths are
  unchanged.
- `scripts/install-fork.ps1` builds only from the new repository. `select-scanner.ps1` and `invoke-selected-scout.ps1` also accept installs
  that were made from the former one, for rollback.
- CI runs for pull requests and for pushes to `main`, no longer for every branch. A newer push does not cancel a running check on `main`.
- Known exception: the browser end-to-end gate is skipped on Windows with Python 3.11 only, because Chrome and Edge refused automation on
  that runner. All other jobs enforce it.

## State of the scanner

- AWS is developed actively. The last services added are API Gateway, OpenSearch, Step Functions, EventBridge, Kinesis, MSK and
  SageMaker. They were tested offline only, not against a live account.
- Azure and Google Cloud are kept working; updates are deferred.
- Open work is in the [improvement plan](docs/modernization/IMPROVEMENT_PLAN_2026-12.md).
