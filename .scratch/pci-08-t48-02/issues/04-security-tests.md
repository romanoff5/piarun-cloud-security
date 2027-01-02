# T48-02.04 — Security tests and provenance controls

Status: ready-for-agent
Blocked by: [T48-02.03](03-functional-tests.md)
Parent: [T48-02](../../pci-08/issues/02-artifact-exclusion-verifier.md) · [Slice plan](../spec.md) · [Programme charter](../../pci-programme/spec.md).
Model tier: Qwen 35B. Execute this slice only. Follow AGENTS.md and the slice plan.

## Objective and inputs
Exercise fail-closed behaviour against synthetic untrusted artifacts and manifests. Reuse the existing verifier and test fixtures; do not test production data or real credential files.

## Work
- Cover prohibited inherited and inactive-provider payloads at all relevant paths (AWS-specific versus shared), forbidden dependency families including conditional/normalised names, inherited/non-AWS entry points, plugins, static and disallowed dynamic imports, reference content, environment-file paths and unsupported nested archives.
- Cover duplicate members, canonical case/path collisions (including Windows), traversal, absolute/drive/UNC paths, unsafe separators, symbolic/hard links, special entries, malformed archives, incomplete manifests, missing or misleading metadata/notices and bounded reads/decompression/member limits. Never extract or execute artifact contents.
- Implement the parent's renamed/reformatted inherited-code positive control using independent synthetic fixtures and a documented deterministic detection mechanism where supported; record its exact detection scope and limitations. Do not claim that hashes or AST scanning establish independent authorship. If the mandatory control cannot be satisfied, block the parent rather than waive it.
- Demonstrate exact offending path/metadata entry and non-zero exit; tests must fail if the rejection only happens for an unrelated error. Correct scoped defects; retain limits and assertions.

## Acceptance and handoff
Run all focused verifier test files (name them explicitly), applicable quick gates and document provenance evidence. All mandatory negative controls reject as expected without accepting partial scans. No real artifact inspection, external dependency, licence change or gate bypass. Stop for .05; report any unresolved mandatory failure.

## Rollback
Revert coherent corrections with their tests only; preserve existing coverage and evidence.
