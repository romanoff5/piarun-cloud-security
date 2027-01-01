# T48-03 — Specify `pyproject.toml`/`MANIFEST.in` allowlists & inactive-provider rules

- **Unique ID:** `T48-03` · **Model tier:** Stronger model · **Ready now:** Yes
- **Objective:** Design the exact target `pyproject.toml`, `MANIFEST.in`, AWS-only requirements file, and setuptools namespace configuration so inactive `piarun/*/azure/**` and `piarun/*/kubernetes/**` coexist in Git without entering AWS-only artifacts.
- **Dependencies:** [T48-01](01-inventory-boundaries.md).
- **Files to inspect:** `pyproject.toml`, `setup.py`, `MANIFEST.in`, `requirements-core.txt`, `requirements-aws.txt`, `constraints/aws-core-py314.txt`, `constraints/aws-core-py314.lock`, `tests/test_packaging.py`, `AGENTS.md`.
- **Expected changes:** Add `.scratch/pci-08/packaging-allowlist-spec.md` with exact draft config sections, explicit `exclude`/`prune` defence-in-depth rules, handling of `tests/` in sdist (`OD-48-2`), namespace-package edge cases (e.g., `piarun/providers/__init__.py` vs subpackages), and draft cutover checklist for `T48-06`.
- **Prohibited changes:** Do not edit `pyproject.toml`, `MANIFEST.in`, `requirements*.txt`, `constraints/*`, or `tests/test_packaging.py`. Do not alter `ticket-50` or `ticket-58`.
- **Implementation guidance:** Prefer explicit allowlist globs (`include = ["piarun", "piarun.model*", "piarun.engine*", "piarun.contracts*", "piarun.providers.aws*", "piarun.report*", "piarun.rules*"]`, exact list updated after ticket 47 adds `piarun.scan*` AWS modules) rather than `piarun*` alone. Ensure `license-files` preserves `LICENSE`, `NOTICE.md`, `CHANGES.md`, `licenses/*.txt`. Record how `OD-48-1` and `OD-48-2` resolve into exact TOML keys.
- **Targeted test commands:** `git diff --check` and markdown relative-link verification.
- **Positive & negative acceptance tests:** Positive: every module identified in `T48-01` maps to an allowlist entry; every notice file maps to `license-files`. Negative: confirm zero wildcard entries can accidentally capture `piarun/providers/azure`, `piarun/providers/kubernetes`, `ScoutSuite/`, or `.reference/`.
- **Rollback procedure:** Delete `.scratch/pci-08/packaging-allowlist-spec.md` / revert commit.
- **Definition of done:** Specification covers wheel, sdist, `Requires-Dist`, entry points, notices, and namespace packages with zero ambiguity left for `T48-06` except listed owner decisions (`OD-48-1`/`2`).
- **Expected output & evidence:** Committed `.scratch/pci-08/packaging-allowlist-spec.md` ready as direct input to `T48-06`.
