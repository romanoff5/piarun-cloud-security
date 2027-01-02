# T48-02.02 — Core implementation and CLI

Status: ready-for-agent
Blocked by: [T48-02.01](01-inventory-contract.md)
Parent: [T48-02](../../pci-08/issues/02-artifact-exclusion-verifier.md) · [Slice plan](../spec.md) · [Programme charter](../../pci-programme/spec.md).
Model tier: Qwen 35B. Execute this slice only. Follow AGENTS.md and the slice plan.

## Objective and inputs
Resume the existing verifier draft. Inspect only `tools/verify_aws_artifact.py`, `tools/aws_artifact_contract.py`, `tools/aws_artifact_paths.py`, `tools/aws_artifact_checks.py` (where present) and targeted existing tool patterns. Do not rewrite working modules.

## Work
- Complete stdlib-only wheel, sdist and application export/directory manifest reading; never execute or extract inspected code. Validate member names, canonical collisions, unsupported entry types and resource bounds; scan content safely with bounded reads. Reject malformed, incomplete or unsupported inputs.
- Implement explicit format-specific payload allowlists, provider/dependency exclusions, metadata and entry-point checks, static import checks, exact mandatory notices and deterministic SHA-256 JSON evidence. Distinguish supplied hashes from verified bytes. Fail closed, report exact problem/member and non-zero status.
- Fix the existing smoke-test failures (if still present): valid wheel metadata and notice layout must be recognised without weakening exclusions. Do not treat a generic failure as a passing negative control.
- Preserve provisional policy and parent contract; no packaging integration, dependency changes or licence decisions. Respect per-file/function complexity limits; split by responsibility only when necessary.

## Acceptance and handoff
Minimal valid synthetic wheel, sdist and manifest exercise each supported path; basic excluded member, metadata and unsafe-path smoke tests fail for intended reasons. Record targeted commands, limitations and remaining test cases. Do not mark the parent done. Stop for .03; retain any incomplete code safely.

## Rollback
Revert only coherent slice changes; preserve earlier work.
