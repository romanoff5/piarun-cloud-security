# PCI-08 / Ticket 48 — Sequential Execution Plan

[Architecture spec](spec.md) · [Parent ticket 48](../pci-01r/issues/48-two-distributions.md) · [Ticket 49](../pci-01r/issues/49-aws-gate.md)

Decomposed into **10 narrow child tasks** sized for incremental execution (one task per session/commit). Tasks marked **Qwen 35B** have bounded files, deterministic assertions, and clear acceptance criteria suitable for a local quantised 35B coding model. Tasks marked **Stronger model** involve cross-cutting packaging, supply-chain, or architecture trade-offs.

## Dependency graph

```mermaid
flowchart LR
    T01["01 Inventory & closure"] --> T02["02 Artifact verifier"]
    T01 --> T03["03 Allowlist & coexistence spec"]
    T01 --> T04["04 Historical reader isolation"]
    T01 --> T05["05 Container & installer spec"]
    T02 --> T08["08 CI, tests & smoke cutover"]
    T03 --> T06["06 Packaging & deps cutover"]
    T04 --> T06
    T05 --> T07["07 AWS-only Dockerfile"]
    T46["Ticket 46"] --> T06
    T47["Ticket 47"] --> T06
    T06 --> T07
    T06 --> T08
    T06 --> T09["09 Install/select scripts"]
    T08 --> T09
    T07 --> T10["10 SBOM & ticket 49/PCI-11/12 handoff"]
    T08 --> T10
    T09 --> T10
```

## Task index

| ID | Task | Ready now? | Blocked by | Model tier |
| --- | --- | --- | --- | --- |
| [T48-01](issues/01-inventory-boundaries.md) | Inventory `piarun` runtime imports, assets & AWS-only closure | Yes | None | Qwen 35B |
| [T48-02](issues/02-artifact-exclusion-verifier.md) | Implement standalone AWS-only artifact verifier + positive controls ([five sequential slices](../pci-08-t48-02/spec.md)) | Yes | T48-01 | Qwen 35B |
| [T48-03](issues/03-allowlist-coexistence-spec.md) | Specify `pyproject.toml`/`MANIFEST.in` allowlists & inactive-provider rules | Yes | T48-01 | Stronger model |
| [T48-04](issues/04-historical-reader-isolation.md) | Verify historical report reading without `ScoutSuite` installed | Yes | T48-01 | Qwen 35B |
| [T48-05](issues/05-container-installer-spec.md) | Draft Python 3.14 AWS-only container & installer migration spec | Yes | T48-01 | Qwen 35B |
| [T48-06](issues/06-packaging-cutover.md) | Cut over `pyproject.toml`, `MANIFEST.in` & AWS-only locked deps | No | T48-03, T48-04, 46, 47, OD-48-1/2 | Stronger model |
| [T48-07](issues/07-aws-only-container.md) | Implement AWS-only Python 3.14 Dockerfile & `.dockerignore` | No | T48-05, T48-06, L-04 (publish), Docker | Stronger model |
| [T48-08](issues/08-ci-packaging-verification.md) | Update `verify_distribution.py`, `test_packaging.py` & CI phases | No | T48-02, T48-06, 46, 47, OD-48-3 | Qwen 35B |
| [T48-09](issues/09-installer-scripts.md) | Update `install-fork.ps1`, `select-scanner.ps1` & rollback checks | No | T48-06, T48-08, 47 | Qwen 35B |
| [T48-10](issues/10-handoff-and-sbom.md) | Assemble SBOM, notice audit & ticket 49 / PCI-11 / PCI-12 handoffs | No | T48-07, T48-08, T48-09 | Stronger model |

## Summary counts

- **Immediately executable (before tickets 46 & 47):** 5 tasks (`T48-01` to `T48-05`).
- **Blocked by tickets 46 & 47 (and owner decisions):** 5 tasks (`T48-06` to `T48-10`).
- **Suitable for local Qwen 35B:** 6 tasks (`T48-01`, `T48-02`, `T48-04`, `T48-05`, `T48-08`, `T48-09`).
- **Requires stronger architectural reasoning:** 4 tasks (`T48-03`, `T48-06`, `T48-07`, `T48-10`).

## T48-02 execution slices (2027-01-02)

The parent T48-02 retains its original scope and dependencies. Its [five-slice plan](../pci-08-t48-02/spec.md) is the execution entry point for the paused local implementation. Verify the checkpoint, then run .01 through .05 sequentially; do not restart completed work. The ten parent-task count is unchanged. T48-08 waits for final T48-02 acceptance.

## Execution rules

- Execute strictly in dependency order, one small reversible commit per task.
- Run targeted checks only on the owner's computer; run full Offline CI on GitHub before integrating cutover tasks (`T48-06`–`T48-10`).
- Keep `tools/architecture_ratchet.py`, `tools/pci_boundaries.py`, `tools/pci_ledger.py`, and `tools/pci_inherited_lines.py` green on every commit.
- Record exact SHAs, commands, hashes, warnings, and limitations in `MODERNIZATION_PROGRESS.md`.
- Do not modify `ticket-50`, `ticket-58`, licences, or mandatory notices, and do not delete inherited code (PCI-11).
- Unblock note: once `T48-02` + `T48-06`–`T48-08` pass, `ticket-50` and `ticket-58` can re-run AWS-only artifact-exclusion checks against real artifacts (subject to `L-04` and review gates).
