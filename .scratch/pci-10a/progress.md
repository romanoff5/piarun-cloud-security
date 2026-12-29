# PCI-10A branch progress

## 2026-12-29 · PCI-10A.02 closeout

- Resumed `ticket-58` from `bcf4cf857e4d0ee1555a280141e5085314a60db6` in the existing isolated worktree. The matrix and review handoff
  commit is `5625c8e258b9291baef129ec421fa7c254f4f26d`. The following local commit records [ticket acceptance](issues/02-coverage.md).
  The AWS worktree, production code, dependency manifests, lockfiles, notices and shared acceptance gates were preserved. No push or merge.
- [Historical disposition](historical-disposition-v1.md) accounts for 181 records and 169 enabled result identities with 50 changed,
  41 replaced, 76 unsupported, 10 retired and four obsolete. Preserve archived IDs and reports, use an independent modern baseline,
  and hold exception translation until individually approved and independently verified. AWS, Azure and GCP own their respective cloud
  findings. Missing evidence or changed coverage cannot resolve a historical finding.
- [Coverage v1.1](coverage-v1.md) defines 47 controls. Identity/RBAC 7, workload isolation 16, network 7, admission 4, workload/image
  hygiene 4, sensitive configuration/storage 6, cluster/node 3. Separate controls carry distinct evidence, such as user versus group,
  seccomp versus AppArmor, and ingress versus egress, while remaining shared across supported normalized workload types. The
  [24 permission grants](permissions-v1.md) are unchanged. Only the allowlisted evidence projection is expanded.
- Known gaps include standalone ReplicaSet/PodTemplate definitions, CPU cap policy, host/runtime or registry evidence, ConfigMap and
  Secret contents, and cloud-managed settings outside the Kubernetes API. A projection that cannot provide approved evidence safely
  yields a collection gap. The [compatibility matrix](compatibility-v1.md) preserves the pin and records version-specific evidence tests.
- **Provenance.** Codex used the owner-approved policy, the [sanitized independent inventory](historical-compatibility-inventory.md),
  and authoritative sources identified in the modern matrix. The reviewer handoff is unchanged and recorded at normalized SHA-256
  `070e275fdf6b1febd5a6db990e840aad3e2eeba3ff2ef9da5d09797fc04e863c`. The implementation session used neither source-level reviewer notes
  nor inherited Kubernetes implementation. This closes the planning requirements for independent behavior, compatibility and recorded
  provenance under the [programme charter](../pci-programme/spec.md).
- **Offline validation.** Ran a local Markdown/table check with `py -3.14 -B -` on Python 3.14.4. Verified exact inventory-to-disposition
  set equality, variants/disabled/unlisted/family accounting, modern uniqueness and seven domain assignments, outcome and source keys,
  minimum permission references, byte-equivalent staged reviewer text, relative links and anchors. Eight malformed examples were rejected.
  An initial validation delimiter matched introductory prose and was scoped to the correct table before rerunning. The existing
  `python -B -m pytest -q tests/test_pci_10a_contract.py` passed all five under the repository offline guard. `git diff --check` passed.
- **Deferred verification.** Tickets 04–06 own capability and safe read-side evidence, and 07–11 own rule behavior. Ticket 12 owns
  managed-cluster runtime compatibility, 13/14 own exception/identity and historical-report interoperability, and 15/16 own independent
  review and any controlled switch. No live assessment, deployment or CI run was performed. [PCI-10A.03](issues/03-auth.md) is
  eligible. Ticket 49 still gates production integration, and a default switch requires separate owner approval.

## 2026-12-29 · PCI-10A.02

- Continued in the isolated `ticket-58` worktree from accepted checkpoint `06fbd811303286421a008f3c0ef181316cdbeb5f`, with
  `origin/main` verified at `4d6d61a6f5e9270e6757023286660ea234507957` in `romanoff5/piarun-cloud-security`. No changes to the AWS checkout.
- [Coverage v1.0](coverage-v1.md), [permissions v1.0](permissions-v1.md), [SDK/platform compatibility v1.0](compatibility-v1.md) and
  the [historical inventory request](historical-inventory-contract.md) were committed in `fe62b98be51410b9ba0efc509d17a77707704bdd`.
  The following local commit updates the [ticket](issues/02-coverage.md) and this handoff. No push, merge, runtime or dependency change.
- This slice implements the [programme charter](../pci-programme/spec.md) requirements for independent behavior, complete evidence,
  compatibility and provenance. Rollback is a local revert of documentation. The coverage and pin-review criteria are met. The historical
  mapping criterion remains blocked on the independent inventory, and PCI-10A.03 is ineligible under the execution plan.

### Validation and provenance

- The offline Python 3.14.4 Markdown/table check found 18 unique control IDs, seven domains, four outcomes per control, 16 source keys,
  24 exact read-only permissions and 27 versioned distributions. It resolved relative links and anchors and checked authoritative URL
  references. Nine deliberately malformed cases were rejected, covering duplicate IDs, missing outcomes, unknown permissions, a wrong
  ticket, a broken source key, a missing domain, a forbidden resource, a write verb and a non-resource wildcard. Manually checked
  applicability, positive and negative evidence, version- and platform-specific limitations and the least-privilege/data boundaries.
- Re-ran the existing `python -B -m pytest -q tests/test_pci_10a_contract.py` in the isolated PCI-10A.01 Python 3.14.4 environment under
  the repository offline guard. Five passed. This exercises the earlier synthetic model/schema contract. No production SDK, provider,
  CLI, report or cross-provider behavior changed in PCI-10A.02, and no new executable test or production file was added.
- Public dependency research used `py -3.14 -m pip --isolated --disable-pip-version-check --no-input install --dry-run --ignore-installed
  --only-binary=:all: --index-url https://pypi.org/simple --report <temp-report> kubernetes==37.0.3 python-dateutil==2.9.0.post0`.
  PyPI metadata and OSV exact-version PyPI queries for the SDK and its resolved graph returned zero matching advisories as of 2026-12-29.
  No SDK was installed or imported, and no live cluster, cloud API, credentials, deployment or CI was used.
- Codex authored the matrices from the [approved specification](spec.md), the accepted [architecture](architecture.md), the dated official
  sources linked in the matrices and the public CIS catalog/terms. No inherited Kubernetes implementation, rule text, templates or
  fixtures were inspected. The CIS screen uses published edition metadata and vendor applicability statements. Independent review,
  per-control CIS mappings under verified terms and fulfillment of the historical inventory remain separate acceptance work.
- Before implementation can make coverage claims, verify transport close/cancellation, explicit cluster binding/auth, data-minimizing
  reads, capability and managed-cloud fixture gates. The candidate SDK conflicts with the pre-3.14 dateutil constraint. Final distribution
  must review GPL-2.0-only/Apache-2.0 compatibility, dependency notices, the complete resolved graph and the AWS-only packaging boundary.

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
