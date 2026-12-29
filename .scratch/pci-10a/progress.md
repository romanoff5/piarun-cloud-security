# PCI-10A branch progress

## 2026-12-29 · PCI-10A.01

- Branch `ticket-58`, isolated worktree. Started at `4d6d61a6f5e9270e6757023286660ea234507957`, the fetched `origin/main` of
  `romanoff5/piarun-cloud-security`. The AWS checkout retained its divergent `main` and uncommitted changes.
- Deliverables are the [architecture and shared-file inventory](architecture.md), the [synthetic contract test](../../tests/test_pci_10a_contract.py),
  this record and the [ticket](issues/01-architecture.md). Production integration and remote publication are pending their separate gates.
- Implementation commit `cc9aa4f8b9e146850e0eaa2ddd2a374a2beed59e`. The following local commit records acceptance on `ticket-58`.
- Meets the [programme charter](../pci-programme/spec.md) requirements for independently specified behavior, durable evidence, compatibility,
  incremental rollback and recorded provenance. Reverting the local changes removes this slice without a migration.

### Provenance

| Field | Record |
|---|---|
| Author and inputs | Codex for `romanoff5`, from the owner assignment, PCI-10A specification at the starting commit, tickets 49/58, ADRs 1–3, glossary, approved Piarun contracts and independent synthetic expectations. |
| Provider references | Official Kubernetes discovery/API concepts, identity and kubeconfig documentation and the official Python SDK project, reviewed on 2026-12-29 and linked in [architecture](architecture.md). No SDK version selected, installed, or supported by this slice. |
| Session exposure | Shared scanner entry point, registry, authentication factory, CLI option definitions, runtime/report entry points and bridge interfaces were located for integration inventory. No inherited Kubernetes adapter source, rule text, templates or fixtures were inspected or imported. Default offline harness validation covers the existing AWS/Azure/GCP fixture catalog. |
| Ownership | Branch-local design, tests and provenance. No production provider, AWS adapter dependency, package or canonical ledger change. Future governed components require their own ledger entries. |
| Review and limits | Author review of diff, imports, correctness, compatibility, security and scope. Independent provenance review is pending ticket 15. Applicable GPL, attribution and notices are preserved. Licensing autonomy remains a programme decision. |

### Validation

- **158 passed** under the repository's `OfflineGuard` in an isolated Python 3.14.4 environment on Windows. The first collection attempt lacked
  `boto3`. Adding it at the repository AWS lock version resolved the error. No tests skipped or xfailed and no warnings reported. No rule
  coverage claimed by this focused run. Exact selection:

  ```text
  python -B -m pytest -q tests/test_pci_10a_contract.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- The five cases in `tests/test_pci_10a_contract.py` also passed in a fresh Python process with a fail-closed import finder for `ScoutSuite`,
  `piarun.providers.aws` and `kubernetes`. Ran `tools.pci_boundaries.problems` on the 48 `piarun` modules loaded by that execution, with zero
  violations. The cases distinguish a complete empty inventory from denied, unsupported and failed reads. The partial case preserves two
  same-name resources in different namespaces, their observed UIDs, both flagged items and the collection gap through the schema 1 mapping.
- Applied the existing architecture ratchet to the changed test with the matching baseline scope. The first scoped invocation compared the
  one-file result to the entire baseline and reported unrelated paths as absent. Matching the baseline and source scopes yielded 88 physical
  lines, zero violations across the ratchet metrics, and no lines exceeding 127 characters. Baseline and exceptions were unedited.
- `python -B tools/pci_ledger.py` passed with 627 governed files and 95 entries. Inherited-line classification found zero changed production
  paths. The inherited-lines baseline is untouched.
  Full-tree source checks that would read inherited Kubernetes material were kept outside this independent session. No live scan, deployment,
  GitHub Actions, browser/SQLite integration suite, package build or full-provider acceptance run took place for this slice.
- Resolved validation tools and direct guard dependencies were `pytest 9.2.0`, `pytest-cov 7.1.0`, `coverage 7.18.1`, `mccabe 0.7.0`,
  `boto3/botocore 1.43.123`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`.

### Acceptance and handoff

| Criterion | Result |
|---|---|
| Actual base, current contracts and dependency directions recorded | Passed. Verified source and existing test paths in [architecture](architecture.md#verified-contracts). |
| Provider-specific boundary demonstrated offline | Passed. Synthetic provider streams into the existing inventory, Assessment Engine and schema 1 map. Runtime import blocks and scoped layer checks passed. |
| Unresolved shared changes, ownership and independent-session source restrictions recorded | Passed. [Parallel development and shared ownership](architecture.md#parallel-development-and-shared-ownership) identifies paths, alternatives, compatibility and gates. |

[PCI-10A.02](issues/02-coverage.md) is the next eligible isolated ticket. It needs the external-contract inventory from a separate reviewer
and supported server/SDK, license/advisory, permissions and evidence matrices. Transport cancellation, stable cluster/item identity and historical
report compatibility need later evidence. Ticket 49 blocks production integration into `main`. The default switch also requires owner approval.
