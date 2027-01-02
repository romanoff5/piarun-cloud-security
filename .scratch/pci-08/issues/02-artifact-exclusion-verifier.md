# T48-02 — Implement standalone AWS-only artifact verifier + positive controls

Status: ready-for-agent (resume existing local checkpoint; not accepted).

- **Unique ID:** `T48-02` · **Model tier:** Qwen 35B · **Ready now:** Yes
- **Objective:** Add a standalone, read-only verifier checking wheel, sdist, and directory/image-export manifests against an explicit AWS-only allowlist and denylist, with synthetic positive-control tests.
- **Dependencies:** [T48-01](01-inventory-boundaries.md).
- **Files to inspect:** `tools/verify_distribution.py`, `tools/pci09a_azure_artifact.py` (patterns only; do not modify), `tools/architecture_ratchet.py`, `docs/architecture-ratchet.md`, `docs/pci/ledger/` (naming conventions).
- **Expected changes:** Add `tools/verify_aws_artifact.py` (<200 physical lines, <=50 lines/function, <=10 cyclomatic complexity), `tests/test_aws_artifact_verifier.py` (<200 lines), and a provenance ledger entry under `docs/pci/ledger/`.
- **Prohibited changes:** Do not wire into `.github/workflows/`, `tools/ci.py`, `pyproject.toml`, `MANIFEST.in`, or `tests/test_packaging.py`. Do not modify any provider code.
- **Implementation guidance:** Use stdlib only (`zipfile`, `tarfile`, `json`, `pathlib`, `re`, `hashlib`). Check: (1) every payload path matches the explicit allowlist, (2) zero prohibited prefixes (`ScoutSuite/`, `piarun/*/azure/`, `piarun/*/kubernetes/`, `piarun/*/gcp/`, `.reference/`, `docker/.env`), (3) `METADATA`/`PKG-INFO` `Requires-Dist` contains zero non-AWS SDKs (`azure-*`, `aiohttp`, `yarl`, `msal*`, `google-*`, `kubernetes`, `aliyun-*`, `oci`, `pydo`), (4) mandatory notices (`LICENSE`, `NOTICE.md`, `CHANGES.md`, `licenses/Apache-2.0.txt`) exist, (5) deterministic SHA-256 JSON manifest output.
- **Targeted test commands:** `python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_aws_artifact_verifier.py`; `python -B tools/architecture_ratchet.py check --base origin/main`; `python -B tools/pci_ledger.py`; `git diff --check`.
- **Positive & negative acceptance tests:** Positive: clean synthetic wheel & sdist with only allowlisted `piarun/` files + notices pass and emit SHA-256 manifest. Negative: planted renamed/reformatted inherited `.py`, `piarun/providers/azure/x.py`, `piarun/providers/kubernetes/x.py`, `.reference/a.py`, `Requires-Dist: azure-identity`, missing `NOTICE.md`, and duplicate archive entries each fail loudly with exact offending member name.
- **Rollback procedure:** Revert the commit adding the verifier, test, and ledger entry.
- **Definition of done:** All unit tests and ratchet/ledger checks pass; file <=200 lines; functions <=50 lines; zero external dependencies added.
- **Expected output & evidence:** Commit SHA, pytest pass count, ratchet output, ledger output, sample manifest schema in commit/progress note.

## Incremental execution (2027-01-02)

Execute the five sequential [T48-02 slices](../../pci-08-t48-02/spec.md) rather than the whole parent in one model turn. Resume the local draft and inventory correction; verify their state before claiming completion. The original requirements above remain mandatory. No slice may independently unblock T48-08. Only final acceptance of T48-02.05 closes this parent.
