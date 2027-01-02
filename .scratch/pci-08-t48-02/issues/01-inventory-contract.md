# T48-02.01 — Inventory correction and verifier contract

Status: ready-for-agent
Blocked by: [T48-01](../../pci-08/issues/01-inventory-boundaries.md) (done; correction verification pending)
Parent: [T48-02](../../pci-08/issues/02-artifact-exclusion-verifier.md) · [Slice plan](../spec.md) · [Programme charter](../../pci-programme/spec.md).
Model tier: Qwen 35B. Execute this slice only. Follow AGENTS.md and the slice plan.

## Objective and inputs
Resume, do not redo, the dependency correction and provisional contract. Inspect the checkpoint, existing local commits/diff, `.scratch/pci-08/aws-only-inventory.md`, the parent ticket and existing `tools/aws_artifact_contract.py` (if present). The prior inventory contained contradictory Windows dependency classifications/counts and an incomplete licence summary.

## Work
- Check pinned/local metadata and environment markers for colorama/pyreadline3, separate direct/transitive/platform/build dependencies and count Windows/Linux closure; correct licence summary including the python-dateutil alternative. Record version mismatches or unavailable pinned metadata as unresolved rather than guessing. Preserve the existing correction commit if correct.
- Review explicit path and asset allowlists, prohibited provider/dependency families, mandatory notices, canonical paths and artifact-specific metadata/entry-point contract. Use provisional restrictive policy for unresolved naming/alias, sdist test inclusion and historical viewer assets; do not resolve owner or legal decisions.
- Record how manifest-only evidence differs from actual bytes; no claims of transitive SBOM or independent authorship from metadata alone.

## Acceptance and handoff
Inventory and proposed contract are consistent and traceable; unresolved claims are not hard-coded as facts. Run documentation/link and applicable quick gates (including `git diff --check`); record exact commands. Preserve corrected inventory, progress record and any existing valid contract work. No packaging/lockfile/provider edits. Stop and record checkpoint for .02; do not repeat scanning.

## Rollback
Revert only the scoped correction if necessary; preserve the draft and historical evidence.
