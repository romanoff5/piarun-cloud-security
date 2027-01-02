# T48-02.01 checkpoint — 2027-01-02

Git: branch `main`, HEAD `177ef3a23d34691db8fbacedb6bfee629b1d928b` (the T48-01 inventory-correction commit, local only). Reference commit `15477e2f8` confirmed as ancestor.

## Completed

### Foundation modules (all new, untracked)

- `tools/aws_artifact_contract.py` — allowlist/prohibition constants (payload areas, provider folders, metadata/notice suffixes, prohibited dependencies, forbidden/dynamic imports). Provisional until T48-03.
- `tools/aws_artifact_paths.py` — safe reading of untrusted archives/manifests: `check_path`, `strip_sdist_prefix`, bounded streaming hashes, duplicate and case-collision rejection, link rejection, size caps (`MAX_MEMBER` 512 MiB, `MAX_TOTAL` 2 GiB), `read_wheel`/`read_sdist`/`read_manifest`.
- `tools/aws_artifact_checks.py` — `payload_problems(members, format_name)` with per-format allowlists (wheel dist-info, sdist single-root-folder, manifest), `metadata_problems`, `notice_problems`, `dependency_problems` (PEP 503), `entry_point_problems`, `import_problems` (AST, static only). Refactored to meet cognitive complexity limit.
- `tools/verify_aws_artifact.py` — CLI: `wheel|sdist|manifest <path> [--output]`, deterministic JSON evidence (`schema: piarun-aws-artifact-manifest/1`), exit 0/1, documented limitations.

### Tests and ledger

- `tests/test_aws_artifact_verifier.py` — 27 synthetic tests covering positive and negative cases for contract, paths, checks and evidence determinism. All pass.
- `docs/pci/ledger/pci08-02-artifact-foundation.json` — provenance ledger entry (kind `tool`, reviewer pending).

## Gates passed

- `python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_aws_artifact_verifier.py` — 27 passed
- `python -B tools/architecture_ratchet.py check --base origin/main` — 0 problems
- `python -B tools/pci_boundaries.py` — 0 problems
- `python -B tools/pci_ledger.py` — 1243 governed files, 137 entries
- `git diff --check` — exit 0

## Resolved defects

1. ~~Sdist single-root-folder stripping~~ — fixed and verified by test.
2. ~~`Requires-Dist: azure-identity` detection~~ — `dependency_problems` receives stripped requirement lines from METADATA/PKG-INFO parsing in `metadata_problems`; verified by test.
3. ~~`.reference/a.py`~~ — leading dot fails `SAFE_NAME`; acceptable fail-closed behaviour, test adjusted to use `reference/`.
4. ~~Entry point target splitting~~ — verified that `piarun.scan.__main__:main` passes and provider-rooted targets are caught.
5. ~~Ratchet compliance~~ — measured, `import_problems` refactored to meet cognitive complexity limit of 15.

## Independent review

Launched subagent review of the implementation against AGENTS.md, PCI-08 and the assignment criteria. Status: running.

## Next steps

1. Wait for review, evaluate findings, fix confirmed defects.
2. Update `.scratch/pci-08/issues/02-artifact-exclusion-verifier.md` and `MODERNIZATION_PROGRESS.md`.
3. Commit `feat(pci-08): implement artifact verifier foundation and contract [skip ci]`.
4. Verify origin/main has not advanced incompatibly, push, verify remote SHA.