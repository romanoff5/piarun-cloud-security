# T48-01 — Inventory `piarun` runtime imports, assets & AWS-only closure

Status: done (2027-01-02). Evidence: [aws-only-inventory.md](../aws-only-inventory.md), commit recorded in [MODERNIZATION_PROGRESS.md](../../../MODERNIZATION_PROGRESS.md).

- **Unique ID:** `T48-01` · **Model tier:** Qwen 35B · **Ready now:** Yes
- **Objective:** Produce a verified, machine-checked inventory of every third-party import, data asset, and legacy coupling inside `piarun/` and `constraints/aws-core-py314.txt`.
- **Dependencies:** None.
- **Files to inspect:** `piarun/**/*.py`, `piarun/report/viewer/**`, `piarun/report/resource_types/**`, `piarun/rules/data/**`, `constraints/aws-core-py314.txt`, `constraints/aws-core-py314.lock`, `requirements-core.txt`, `requirements-aws.txt`.
- **Expected changes:** Add `.scratch/pci-08/aws-only-inventory.md` with exact import list, asset extensions/paths, transitive closure diff (`aws-core-py314.txt` vs `piarun`-only AWS deps), and confirmation of zero `ScoutSuite` / `includes.zip` / non-AWS SDK references.
- **Prohibited changes:** Do not edit `pyproject.toml`, `MANIFEST.in`, `requirements*.txt`, `constraints/*`, `ScoutSuite/**`, `piarun/**`, or tests.
- **Implementation guidance:** Run an AST import scan excluding `tests/` and split `piarun/providers/aws/` from all other `piarun/` subpackages. Flag any non-AWS asset or `includes.zip` / CDN reference in `piarun/report/viewer/`. Keep the script ephemeral (do not commit throwaway scripts) or stay read-only.
- **Targeted test commands:** `python -B tools/pci_boundaries.py`; `git diff --check`.
- **Positive & negative acceptance tests:** Positive: `asyncio_throttle`, `boto3`, `botocore` are explicitly traced to their importing files and licence metadata. Negative: script exits non-zero if any `ScoutSuite`, `azure`, `google`, `kubernetes`, `aiohttp`, or `yarl` import appears in `piarun/`.
- **Rollback procedure:** Delete `.scratch/pci-08/aws-only-inventory.md` / revert the commit.
- **Definition of done:** All third-party imports, data files, and candidate AWS-only transitive packages match live AST inspection; zero broken links; `git diff --check` exits 0.
- **Expected output & evidence:** Committed `.scratch/pci-08/aws-only-inventory.md` with exact command output summary, Python version, and pinned package versions.
