# T48-02.05 — Final acceptance and controlled integration

Status: ready-for-agent
Blocked by: [T48-02.04](04-security-tests.md)
Parent: [T48-02](../../pci-08/issues/02-artifact-exclusion-verifier.md) · [Slice plan](../spec.md) · [Programme charter](../../pci-programme/spec.md).
Model tier: Qwen 35B. Execute this slice only. Follow AGENTS.md and the slice plan.

## Objective and inputs
Verify the complete parent T48-02 against the exact candidate and reconcile all slice evidence. Inspect changed files and parent acceptance, not the entire repository.

## Work
- Confirm prior local work, inventory correction and all valid tests remain; review the final diff for correctness, security, architecture, provenance, scope and concurrent changes. Record the ledger entry under `docs/pci/ledger/` following existing conventions.
- Execute focused verifier tests (explicit filenames), `python -B tools/architecture_ratchet.py check --base origin/main`, `python -B tools/pci_boundaries.py`, `python -B tools/pci_ledger.py`, applicable `tools/pci_inherited_lines.py` gate using its documented interface, and `git diff --check`. Record command, SHA, exit code, pass count and limits; no full suite.
- Update parent and all slice statuses only with verified evidence, link sample manifest schema, usage, supported formats, positive/negative controls and limitations. Record progress in MODERNIZATION_PROGRESS.md. Do not accept ticket 48, 49 or actual distribution isolation.
- Reconcile against current origin/main without overwriting concurrent work. Commit validated changes using normal repo workflow. Push only under owner authorisation (use `[skip ci]` for this assignment) and verify remote SHA/ancestry. No force push, hook bypass, branch deletion or CI trigger.

## Definition of done and handoff
Every parent requirement and slice passes, no outstanding mandatory defect; all architecture/provenance checks pass, no external dependencies. Report precise commit/remote SHA (if pushed), changed files, commands/counts and unresolved downstream owner decisions. If blocked, record exact blocker and preserve work; no false PASS. Stop; T48-08 still waits for T48-06 and other listed dependencies.

## Rollback
Revert validated verifier commits as a unit if required; do not alter packaging or remove historic evidence.
