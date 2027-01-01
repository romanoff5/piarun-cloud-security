# T48-05 — Draft Python 3.14 AWS-only container & installer migration spec

- **Unique ID:** `T48-05` · **Model tier:** Qwen 35B · **Ready now:** Yes
- **Objective:** Document the exact target design for `docker/Dockerfile-aws-only`, `.dockerignore` allowlist, and `scripts/{install-fork,select-scanner,invoke-selected-scout}.ps1` migration (no runtime edits yet).
- **Dependencies:** [T48-01](01-inventory-boundaries.md).
- **Files to inspect:** `docker/Dockerfile-base`, `docker/Dockerfile-aws`, `docker/build.sh`, `docker/bin/container-install-scoutsuite.sh`, `docker/LICENSE`, `.dockerignore`, `scripts/install-fork.ps1`, `scripts/select-scanner.ps1`, `scripts/invoke-selected-scout.ps1` (do **not** read `docker/.env` or `docker/config/*.env`).
- **Expected changes:** Add `.scratch/pci-08/container-installer-spec.md` covering: multi-stage Python 3.14 slim build, explicit `COPY` of AWS-only wheel + locked constraints + notices (`docker/LICENSE` preserved), non-root user, no `ScoutSuite`/multi-cloud SDKs/cloud CLIs unless approved, no publishing until `L-04` resolved, and exact PowerShell changes needed in `T48-09` (preserving rollback to prior validated installs).
- **Prohibited changes:** Do not read `docker/.env` or `*.env` files. Do not edit Dockerfiles, `.dockerignore`, `scripts/*.ps1`, or build/start Docker containers. Do not remove `docker/LICENSE`.
- **Implementation guidance:** Compare every line of `install-fork.ps1` and `select-scanner.ps1` that hard-codes `ScoutSuite`, `5.14.0+romanoff5.main`, `combined-py314.txt`, or `scout.exe`, and list exact replacement parameters gated on `OD-48-1`. Call out `L-04` explicitly as image-publication blocker.
- **Targeted test commands:** `git diff --check` and markdown relative-link verification.
- **Positive & negative acceptance tests:** Positive: spec accounts for every notice (`LICENSE`, `NOTICE.md`, `CHANGES.md`, `licenses/*.txt`, `docker/LICENSE`), exact Python 3.14 base, hash-locked install, and rollback path. Negative: spec includes zero references to `combined-py311.txt`, `FROM scoutsuite-fork-base:local`, `ScoutSuite`, or `.env` files in the target image.
- **Rollback procedure:** Delete `.scratch/pci-08/container-installer-spec.md` / revert commit.
- **Definition of done:** Complete actionable blueprint ready for `T48-07` and `T48-09`; zero `.env*` files read; zero links broken.
- **Expected output & evidence:** Committed `.scratch/pci-08/container-installer-spec.md` with checklist of hard-coded legacy lines and image-publication legal gate (`L-04`).
