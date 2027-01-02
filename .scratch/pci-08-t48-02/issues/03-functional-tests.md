# T48-02.03 — Functional tests and correctness

Status: ready-for-agent
Blocked by: [T48-02.02](02-core-implementation.md)
Parent: [T48-02](../../pci-08/issues/02-artifact-exclusion-verifier.md) · [Slice plan](../spec.md) · [Programme charter](../../pci-programme/spec.md).
Model tier: Qwen 35B. Execute this slice only. Follow AGENTS.md and the slice plan.

## Objective and inputs
Create focused synthetic tests for the existing verifier; inspect the parent and checkpoint, verifier modules and `tests/test_aws_artifact_verifier.py` or existing split test files. Use tmp_path or equivalent temporary files, no real assessments.

## Work
- Test valid wheel, sdist and directory/export manifest layouts with shared/AWS assets, proper metadata, notices, allowed entry points and supported CLI exit codes.
- Test deterministic JSON ordering, member sizes, SHA-256 hashes, same-input repeated results, declared versus verified manifest hashes, exact errors for missing notices/metadata, unknown paths and malformed requirements. Check case/underscore/hyphen normalization, extras, version constraints and markers.
- Correct only defects exposed by these tests; retain all existing positive and negative assertions. Keep each handwritten source/test file within ratchet limits.

## Acceptance and handoff
Run `python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_aws_artifact_verifier.py` (explicitly name additional focused test files if split) and applicable quick gates. Valid artifacts pass for the correct reason; invalid fixtures fail for the intended reason; manifest limitations are explicit. Record exact commands/counts and remaining adversarial cases. Stop for .04.

## Rollback
Revert scoped fixes/tests together if necessary; no test deletion as a workaround.
