# T48-02 — Incremental verifier delivery

Date: 2027-01-02. Status: implementation checkpoint pending verification.
Parent: [T48-02](../pci-08/issues/02-artifact-exclusion-verifier.md) · [PCI-08 architecture](../pci-08/spec.md) · [Programme charter](../pci-programme/spec.md).

The original T48-02 requirements remain authoritative. These five sequential slices allocate the existing scope without reducing any acceptance criterion or authorising packaging cutover. T48-08 still depends on acceptance of the entire parent, not an individual slice.

| Slice | Scope | Initial state |
| --- | --- | --- |
| [T48-02.01](issues/01-inventory-contract.md) | Inventory correction and contract | Verify local checkpoint |
| [T48-02.02](issues/02-core-implementation.md) | Core read-only implementation | Resume existing draft |
| [T48-02.03](issues/03-functional-tests.md) | Functional tests and corrections | After .02 |
| [T48-02.04](issues/04-security-tests.md) | Adversarial tests and provenance controls | After .03 |
| [T48-02.05](issues/05-final-acceptance.md) | Gates, evidence and integration | After .04 |

## Resume and resource discipline

- The owner paused a local implementation. Locate the existing worktree and optional local `.scratch/pci-08/t48-02-checkpoint.md`; inspect Git status and changed-file summaries before editing. The remote plan does not certify local code or its test results. Preserve every legitimate local change and existing correction commit.
- Fetch latest origin/main; reconcile the remote documentation and any concurrent work without discarding changes, automatic stashing, destructive reset or editing another active worktree. If the overlap cannot be safely reconciled, stop and report it. Do not fetch or read secrets, excluded directories, customer data or actual confidential reports.
- Execute one slice at a time; stop at its checkpoint. Reuse the current session when practical or start a fresh session with only the slice link and checkpoint. Target approximately 10–25 minutes per slice, not a deadline or reason to waive checks. Limit file reads and terminal output to relevant summaries. No subagents by default; no repeated inventory or repository-wide scans unless a gate specifically requires one.
- Record status, exact baseline and checkpoint SHA (if committed), modified paths, test commands/results, remaining defects and next action. Use small reversible local commits only when applicable quick gates pass and the slice is coherent. Otherwise retain uncommitted changes safely and record a checkpoint; never commit a broken slice merely to meet a time target. Do not publish incomplete verifier implementation to main. Owner push authorisation and existing hook/protection rules remain applicable.
- Preserve the 200-line architecture ratchet, provenance and independent authorship, offline tests and all security/correctness criteria. No full local suite, extra environments, external dependencies, live APIs, packaging cutover, provider changes, licence changes, deployment or CI trigger for these slices. Mandatory later full CI remains unchanged.
- Distinguish a synthetic verifier pass from actual AWS-only distribution acceptance. Unresolved policy decisions (OD-48-1/2, historical assets, L-04) are not waived. Do not claim that lexical/AST detection proves authorship.
- Before final acceptance review all parent criteria and all five slice results. Stop on any mandatory failure; make no more than two unsuccessful fixes for one issue before reporting it.

## Rollback

Preserve the paused worktree and evidence. Revert coherent task commits only when authorised; do not delete uncommitted work. Documentation-only decomposition may be reverted separately. No historical records or notices are removed.
