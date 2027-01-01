# PCI-10A branch progress

## 2027-01-01 · Reconciliation with `main`, follow-up review, PCI-10A.31

- `ticket-58` contains `origin/main` at `3938b3289` (merge `52b0b3a74`). `2d0677cce` pins SDK 37.0.3 for Python 3.14, without which 24 tests fail in the CI.
- The [follow-up review](followup-review.md) of tickets 20 to 30 found no path to a false secure result. It names what still blocks the integration:
  ticket 49, the licence question, and tickets 14 to 16.
- [PCI-10A.31](issues/31-valid-declarations.md) corrects five audit findings that had no ticket, one of them a false secure result, and gives the others a
  disposition. 1,223 guarded tests pass.
- [PCI-10A.32](issues/32-scanner-filter.md): the scanner reads the object lists itself and keeps the approved fields only, by decision of the owner. With it
  the adapter assesses a cluster from raw API lists for the first time, offline with synthetic data. 1,291 guarded tests pass.
- The [user guide](../../docs/wiki/Kubernetes-Authentication-and-RBAC.md) says what the adapter supports and what it cannot do yet. Its check for `pods/exec`
  asked about a Pod with the name `exec` and is corrected.

## 2026-12-30 · PCI-10A.20–30 audit remediation

- Handover `4502d9ac70c75eaa91496f1920f1521f3df017ba`; ticket specifications and [review](remediation-review.md) committed
  as `12eaaa2d52ea6c9a6629448d7266f96406d33d60`. The guarded selection repeated 912 passes on 3.14.4 with SDK 37.0.3.
- [PCI-10A.30](issues/30-condition-tests.md#acceptance-evidence) adds 84 cases and detects all eight scoped evaluator changes.
  The test-source commit and its parent identify the branch-local delta and rollback. No runtime or permission change.
- The [combined acceptance](remediation-acceptance.md) records all eleven remediations, local commit SHAs and 1,195 passing tests.
  The isolated branch is ready for independent follow-up. The 47 controls and 24 read-only grants passed their applicable checks.

## 2026-12-30 · PCI-10A.17-19

- Three repairs from the independent audit of `ffa7d452747d3069326b88bff733dac753c8dc24`, on isolated `ticket-58` from that commit:
  tickets `d108330a482989af5dca20d42e507cc91a8f1c8d`,
  [PCI-10A.18](issues/18-admission-subresource-wildcard.md) `5115c016e04832ba0cc304b48e203b7d3c1d0e70`,
  [PCI-10A.17](issues/17-pod-os-scope.md) `c8aea520f8f91fe0dfef3eba1fa7acd6df52c96c`,
  [PCI-10A.19](issues/19-constrained-impersonation.md) `ff87b09fcf306cf498ab3f9b785270e3cfa495c6`.
  This follow-up records acceptance. All three are done. One criterion of 18 contradicted the coverage matrix. The owner
  [corrected it](issues/18-admission-subresource-wildcard.md#decision-on-ad-04): AD-04 stays incomplete when no deny binding covers a request.
- Changed product files: `admission_matching.py`, `workload_rule.py`, `workload_evidence.py`, `workload_profile.py` (docstring) and
  `rbac_permissions.py` in `piarun/rules/kubernetes`. New tests: `tests/test_pci_10a_admission_resources.py`,
  `tests/test_pci_10a_workload_os.py`, `tests/test_pci_10a_impersonation.py`. The Pod fixture declares no OS by default, and five other test
  files were adapted. [Coverage](coverage-v1.md) is revised once, to v1.2. Rule IDs, severities, the 24 grants, projected
  fields, shared engine, model, contracts, dependencies and packaging did not change.
- **912 tests** pass with the selection of [PCI-10A.14–.16](#2026-12-30--pci-10a1416-independent-readiness) under the offline guard and the
  import finder that rejects `ScoutSuite` and `piarun.providers.aws`: 699 before, 15 for ticket 18, 123 for ticket 17, 75 for ticket 19. No
  skips, xfails or pytest warnings. Windows Python 3.14.4, `kubernetes 37.0.3`, packages of the environment unchanged. The new tests failed
  first: 6, 99 and 29. Afterwards 21 single mutations, made in memory, each failed at least one test.
- `tools/architecture_ratchet.py check` (1784 files), `tools/pci_boundaries.py` and `tools/pci_ledger.py` (769 governed files, 124 entries)
  report zero problems. This time the first two ran on the whole tree. They process inherited files as data and printed only counts. The
  127-character check, `pip check`, local links, offline Chromium and the 120-entry private wheel passed. The scale run with 1,500 Pods and
  20 policies completed; the large run was not repeated.
- Provenance: Claude Code (Claude Opus 5.6). The session read the independent Piarun code and tests, these tickets and the v1.37.4 sources
  linked in the ledger. It opened no inherited Kubernetes file or history. Six ledger entries of rules and tests name what it changed, and
  three more name the changed fixtures. Independent review is pending.
- No push, merge, pull request, workflow or live assessment. Ticket 49 and PCI-10A.14 to .16 are unchanged. The version checks of WI-10 and
  WI-14 (audit finding K8S-06) are not part of this work. To roll back, revert the commit of a ticket.

## 2026-12-30 · Publication-only reconciliation

- The owner authorized importing `origin/main` into isolated `ticket-58` for publication before Ticket 49. Merge
  `f520aa9895e5c7199784a7ff7d1ff11fd8ce75fe` preserves the accepted `24ee015a5441f25a2afef9e6698a70272580f850` checkpoint
  and adds `origin/main@efc550a46df8bc113bdc401985428cb2657b1f0c` as its second parent. There were no conflicts. The merge
  preserved Kubernetes acceptance, provenance and source files from the first parent. Shared production files, package manifests
  and dependency constraints match the second parent. The isolated SDK remains 37.0.3. The shared lock remains at 36.0.3.
- The same guarded regression selection below passed **699** tests after reconciliation. Scoped architecture and import checks
  passed for 99 files. `python -B tools/pci_ledger.py` reported 769 governed files and 124 entries. `pip check`, link and diff checks,
  offline Chromium and the private 120-entry installed-wheel smoke passed. The 47 controls and unchanged 24 grants retain their
  existing acceptance evidence. The candidate scale run retained all 6,000 Pods, checked the expected selections and produced 82.36 MiB,
  matching the earlier measured payload size.
- This exception covers publication of the isolated branch. Ticket 49 still governs production integration and formal acceptance.
  The [post-gate checklist](pre-gate-readiness.md#integration-checklist-after-ticket-49), projector and report limits, legacy paths
  and separate switch approval remain open.

## 2026-12-30 · PCI-10A.14–.16 independent readiness

- Resumed `ticket-58` from `d3b43ccacc93b1ef4cd269bd93a7b3badee6dc67`. Boundary fixes in
  `f2a65b2a82ba2c4b9ba14b3dfe4361f01d99d116` address omitted discovery members, canonical explicit and automatic token origins,
  metadata-only native SDK access, matching projector origin, and ClusterRole label minimization. Added regressions and preserved
  all 47 controls and the 24 approved grants. The read-only reviewer examined the starting checkpoint separately, then re-reviewed
  the changes. It reported 313 focused baseline passes, 223 follow-up passes and 23 final targeted passes. See the [review](pre-gate-readiness.md).
- Reporting preparation `e8125df8c38292316d46f8c4cd4870577a2ed3f5` adds independent archive, CLI and scoped-member candidates under
  `tests/pci_10a_*_candidate.py`, strengthens the schema 1 candidate and updates the synthetic round trips and private wheel.
  Historical report envelopes retain original fields and bytes. Named modern members require matching identity and evidence before
  an exception applies. Production report restoration, CLI dispatch, packaging and actual compatibility remain open.
- Ran **699 tests** under guarded Windows Python 3.14.4 with SDK 37.0.3, pytest 9.2.0 and zero skips, xfails or pytest warnings.
  In a `python -B -` process, the import finder rejected `ScoutSuite` and `piarun.providers.aws`. The file list was expanded before
  calling `pytest.main` with this selection.

  ```text
  -q --tb=short -p no:cacheprovider tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_mapping_fields.py tests/contract/test_mapping_changes.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- `py -3.14 -B .scratch/pci-10a/verify-reporting-browser.py` passed with Chromium 153.0.8010.12. The local
  `verify-reporting-package.py --builder <builder-python> --runtime <runtime-python>` smoke built, checked and installed a 119-entry
  private wheel without network dependency resolution. The scoped architecture ratchet, 127-character check and import-boundary
  validation passed for 99 source files. `python -B tools/pci_ledger.py` reported 683 governed files and 117 entries, and
  `python -B -m pip --disable-pip-version-check check` passed. No inherited Kubernetes implementation, templates or fixtures were inspected.
- The [guarded scale measurements](pre-gate-readiness.md#synthetic-resource-and-report-measurements) retained all 6,000 projected Pods
  across 24 pages. The 80-policy selective assessment took 14.95 s without tracing. Schema 1 encoded 22.07 MiB. The item evidence
  candidate encoded 82.36 MiB, which needs a budget and viewer check for the production composition. The SDK and its dependencies match
  all 27 reviewed versions. The 2026-12-30 OSV query returned no advisory matches. Production license and notice decisions
  remain open. No unapproved output caps or dependency changes were introduced.
- [Ticket 49](../pci-01r/issues/49-aws-gate.md) remains `needs-triage`, pending ticket 48. The post-gate integration and reversible
  switch are [prepared](pre-gate-readiness.md#integration-checklist-after-ticket-49). Formal acceptance, production projection and
  licenses, old report restoration, cross-provider regression and owner switch approval remain open. The observed remote `main` at
  `7b297915f` is outside `ticket-58` ancestry by 39 commits, so the existing pre-push rule prevents publication. No remote `ticket-58`
  exists. No push, merge, CI workflow or live assessment ran. The suspended AWS draft was preserved in local `ticket-37@ddeb2b4de`.

## 2026-12-30 · PCI-10A.14

- Resumed isolated `ticket-58` from `8d1b43d52f094a9ad8d0281d89297e2cf922050e` and continued the five existing files.
  Preparation `40dd3aa2c5bd76c8aff4401b5a2907102dcb19df` adds `tests/pci_10a_schema1_candidate.py`,
  `tests/test_pci_10a_reporting.py`, `tests/test_pci_10a_reporting_exceptions.py`, `tests/test_pci_10a_cli_boundary.py`, and
  `.scratch/pci-10a/verify-reporting-package.py` plus `.scratch/pci-10a/verify-reporting-browser.py`.
  Updated [architecture](architecture.md#pci-10a14-reporting-integration-proposal) and added
  [provenance](../../docs/pci/ledger/pci10a-kubernetes-reporting-preparation.json). This follow-up records
  [preparation evidence and blockers](issues/14-reporting.md#isolated-preparation-complete--2026-12-30).
- The candidate recovers distinct named-member rows and checks counts, subject identities, duplicate members and unknown paths
  against the compatible finding view. Exact modern exceptions survive reordering and readback and reject recreated resource instances.
  The prepared CLI hands an explicitly selected file and context to the existing session without altering the file. The candidate wheel
  preserves notices and depends on `kubernetes==37.0.3`. The real scanner entry points, shared codecs and dependency files were outside this slice.
- Ran under Windows Python 3.14.4 with `pytest 9.2.0`, `mccabe 0.7.0`, `kubernetes 37.0.3` and `pip 26.0.1`. The repository
  offline guard ran in a fresh `python -B -` process that rejected `ScoutSuite` and `piarun.providers.aws` imports. Focused preparation
  tests passed **25** cases. The guarded regression selection below passed **673** cases with no skips, xfails or pytest warnings.
  Python expanded the Kubernetes test pattern into explicit paths before invoking pytest.

  ```text
  -q --tb=short -p no:cacheprovider tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_mapping_fields.py tests/contract/test_mapping_changes.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- `py -3.14 -B .scratch/pci-10a/verify-reporting-browser.py` passed with local Playwright 1.63.0 and Chromium 153.0.8010.12.
  The offline context denied requests and blocked service workers. Both codecs retained actionable evidence as escaped text.
  `python -I -B .scratch/pci-10a/verify-reporting-package.py --builder <builder-python> --runtime <runtime-python>` built and installed
  a 116-entry private wheel. The temporary Python 3.14 builder used the locally installed `setuptools 84.2.1` and the existing isolated
  runtime had the pinned SDK. Build and installed smoke denied socket connections. Installation used a local wheel with `--no-index`
  and `--no-deps`. Verified inventory, license files, dependencies, installed imports and finding round trip. The draft needed corrections
  to its build metadata, namespace package discovery and transport import before the wheel check.
- Scoped architecture metrics and boundary checks passed for 94 files. `python -B tools/pci_ledger.py` reported 683 governed files
  and 116 entries. `python -B -m pip --disable-pip-version-check check` and `git diff --check` passed. No inherited Kubernetes source,
  fixtures or templates were inspected.
- Isolated preparation is complete. [Ticket 49](../pci-01r/issues/49-aws-gate.md) remains `needs-triage`, pending ticket 48, on
  `main` and `origin/main` at `969190a1ee6bee87dc9984a9909fa59e092eb1ed`. Full PCI-10A.14 acceptance still needs AWS-only artifact
  exclusion evidence, production compatibility/CLI/report coordination, historical restoration and cross-provider gates. The AWS
  checkout was preserved. No production install, live assessment, workflow, push, merge or PCI-10A.15 work ran.

## 2026-12-30 · PCI-10A.13

- Resumed isolated `ticket-58` from `0b25bdf28294375ad72165f219be529b185f9888` with local `origin/main` at
  `fe1e8ca9c98fb642cb2605b4f0a80b4d3e9add8c`. Implementation `7f1397ab0450699b0eeff308d4cf97a322a7382c` adds tests for
  [engine integration](../../tests/test_pci_10a_engine_integration.py), [identity and exceptions](../../tests/test_pci_10a_engine_identities.py),
  and [historical disposition](../../tests/test_pci_10a_engine_disposition.py). It updates the [architecture](architecture.md#pci-10a13-engine-integration-evidence)
  and [provenance ledger](../../docs/pci/ledger/pci10a-kubernetes-engine-tests.json). This follow-up records
  [acceptance](issues/13-engine.md#acceptance-evidence--2026-12-30).
- Coverage v1.1 and the shared engine now have an isolated composition check for all 47 rules. Four outcomes, incomplete scope and
  observed violations remain distinct. The historical disposition v1.0 accounts for all 181 records and 169 enabled identities in the
  independent reviewer inventory at `bcf4cf857e4d0ee1555a280141e5085314a60db6`. Resource paths, instance UID and named members
  support engine evidence. Historical IDs and exceptions retain their source scope.
- Ran the repository offline guard under Windows Python 3.14.4 with `kubernetes 37.0.3`, `pytest 9.2.0`, `mccabe 0.7.0`,
  `boto3 1.43.123`, `botocore 1.43.127`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`.
  A fresh `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports and passed the following file selection
  to `pytest.main`. **610 tests passed**, including **19 new cases**. No skips, xfails or pytest warnings were reported.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- The initial focused run found a test assumption about the sort order of secure and insecure items. The test now compares independent
  expected identities and outcomes, with determinism verified separately across submission orders. The scoped architecture ratchet,
  dependency direction and 127-character check passed on 88 independent Kubernetes source/test files.
  `python -B tools/pci_ledger.py` passed with 683 governed files and 115 entries. `python -B -m pip --disable-pip-version-check check`,
  the local Markdown links and `git diff --check` passed. No inherited Kubernetes implementation, rule text, templates or fixtures
  were inspected.
- [PCI-10A.14](issues/14-reporting.md) is eligible for isolated preparation and remains unstarted. Schema 1 may lose per-container
  evidence and counts when item paths collide, and raw container names do not satisfy the shared exception key format. Resolve
  these before treating saved evidence or member-level exceptions as equivalent. Legacy report interoperability, a production
  projection, registration, and packaging remain separate gates. The 24 grants and pinned SDK carry forward. No live assessment,
  workflow, push or merge took place. Ticket 49 still gates integration into `main`.

## 2026-12-29 · PCI-10A.12

- Resumed isolated `ticket-58` from `c7585cfc30420f80787b4e2b08b2899cd4fee2d9` with local `origin/main` at
  `fe1e8ca9c98fb642cb2605b4f0a80b4d3e9add8c`. Implementation `dd603dbc92119e9e3079f00655e458497f75ddd0` adds
  [platform](../../tests/test_pci_10a_compatibility.py) and [version/SDK](../../tests/test_pci_10a_compatibility_features.py) fixtures,
  extends [auth configuration tests](../../tests/test_pci_10a_auth_config.py), and updates the
  [compatibility matrix](compatibility-v1.md#offline-validation-from-pci-10a12) and
  [provenance ledger](../../docs/pci/ledger/pci10a-kubernetes-compatibility-tests.json).
  This local follow-up records [acceptance](issues/12-managed.md#acceptance-evidence--2026-12-29).
- The approved platform targets now have 18 synthetic discovery, projected list and assessment scenarios across 1.36.8 and 1.37.4.
  Stable API intersection, 1.38.0 forward limits, Windows decisions, pinned model decoding and vendor exec rejection have separate
  fixtures. Scoped paths and stable discovery are asserted. A hidden or incomplete provider capability leaves the dependent
  decision unknown, preserving visible declarations and avoiding claims of effective enforcement.
- Ran the repository offline guard under Windows Python 3.14.4 with `kubernetes 37.0.3`, `pytest 9.2.0`, `mccabe 0.7.0`,
  `boto3 1.43.123`, `botocore 1.43.127`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`.
  A fresh `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports and passed the following file selection
  to `pytest.main`. **591 tests passed**, including **46 new cases**. No skips, xfails or pytest warnings were reported.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- The architecture ratchet, dependency direction and 127-character check passed on 85 independent Kubernetes source/test files.
  An initial architecture run found a discovery fixture over the cognitive limit and a test signature over the parameter limit.
  Both passed after separating the discovery formats and using a release tuple. The first fixture run clarified that a proven
  server version item can sit in an incomplete cluster finding and that partial pages emit `IncompleteProjection`.
  `python -B tools/pci_ledger.py` reported 683 governed files and 114 entries. `python -B -m pip --disable-pip-version-check check`,
  the local Markdown links and `git diff --check` passed. No inherited Kubernetes implementation, rule text, templates or fixtures
  were inspected.
- [PCI-10A.13](issues/13-engine.md) is eligible and remains unstarted. Actual provider rollout, identity, live capability,
  approved production projection, and registration and reporting remain separate gates. The 24 grants and SDK pin carry forward.
  No live assessment, workflow, push or merge took place. Ticket 49 still gates integration into `main`.

## 2026-12-29 · PCI-10A.11

- Resumed isolated `ticket-58` from `24a7c07464a880cb2eed8df1d0d35205a51707f9` with the local `origin/main` tracking ref at
  `fe1e8ca9c98fb642cb2605b4f0a80b4d3e9add8c`. Implementation `5e52989d506f98df994ba4eae6faacb781c04d40` adds six
  [storage controls](../../piarun/rules/kubernetes/storage.py) and their evidence, profile and relationship code, plus four synthetic
  test files and two existing transport-test cases. Updated [coverage](coverage-v1.md) and [permissions](permissions-v1.md) and added
  branch-local [component](../../docs/pci/ledger/pci10a-kubernetes-storage.json) and
  [test](../../docs/pci/ledger/pci10a-kubernetes-storage-tests.json) provenance. This local commit records [acceptance](issues/11-storage.md).
- Before this slice the projected inventory had no sensitive-configuration and storage decisions. The rules now evaluate scoped
  all-key environment and volume references, approved non-hostPath types, claim retention, declared native backing and single-Pod access.
  The projector accepts two additive fields for approved reference evidence. Legacy ambiguous shapes stay unknown. A complete StorageClass
  list supplies a default-selection observation, and partial storage pages mark affected records. The existing schema 1 mapper preserves
  these observations. No changes were required to the 24 permissions, transport, dependencies or registration.
- Bound claim decisions require reciprocal namespace, name and UID. Unbound retention distinguishes a named class, no class and an
  ambiguous default. Bound PV policy is assessed separately. `ReadWriteOncePod` requires verified CSI capability for the PV instance
  and matching claim and volume declarations. Empty native Secret volume item lists are interpreted for the verified Kubernetes
  1.36/1.37 target. Physical backing, mount state, storage encryption, backups and actual deletion remain unverified.
- Ran the repository offline guard under Windows Python 3.14.4 with `kubernetes 37.0.3`, `pytest 9.2.0`, `mccabe 0.7.0`,
  `boto3 1.43.123`, `botocore 1.43.127`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`. A fresh
  `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports before running `pytest.main` on the explicit files
  expanded from this selection. **545 tests passed**, including **26 new cases**. No skips, xfails or warnings were reported.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- The scoped architecture ratchet and dependency check covered 83 files with zero problems after wrapping overlong lines. The
  canonical ledger validator passed with 683 governed files and 113 entries, and `python -m pip check` and `git diff --check` passed.
  Sources were verified against the v1.37 official Kubernetes documentation and tagged behavior for v1.36.8 and v1.37.4. No inherited
  Kubernetes implementation, rule text, templates or fixtures were inspected. The tests reject named and metadata-only Secret reads
  before the connector and preserve valid declarations alongside incomplete projected evidence in schema 1.
- [PCI-10A.12](issues/12-managed.md) is eligible and remains unstarted. Production needs an approved projection and later managed,
  package, registration and report gates. The AWS checkout was preserved, and no live assessment, workflow, deployment, push or merge
  ran. A local revert restores the preceding isolated checkpoint without affecting external state.

## 2026-12-29 · PCI-10A.10

- Resumed isolated `ticket-58` from `ad282019330d16adae8b57c4c279fd21b87d1b11` with the local `origin/main` tracking ref at
  `c1112d05db200b3b2cd8f92e3795a7f89f138754`. Implementation `7c08227e21fdec9cd6eebc4954f79721f1b8621a` adds seven
  [cluster and admission rules](../../piarun/rules/kubernetes/cluster.py), explicit version and policy profiles, and four synthetic test
  files. Updated [coverage](coverage-v1.md), [permissions](permissions-v1.md), and the collection tests for independent list completion.
  Added branch-local [component](../../docs/pci/ledger/pci10a-kubernetes-cluster.json) and
  [test](../../docs/pci/ledger/pci10a-kubernetes-cluster-tests.json) provenance. This local commit records [acceptance](issues/10-cluster.md).
- Before this slice the projected inventory had no admission or cluster configuration decisions. The new rules assess Namespace enforce
  labels and pins, the intersection of validating policy and deny-binding scope, failure handling, and dated server/kubelet version and
  skew policy. Scope narrowing accounts for resource exclusions, named matches, subresources and observed Namespace labels. Unresolved
  equivalent resources, object selections, match conditions and parameter scope stay unknown. Opaque CEL, parameter objects and runtime
  admission outcomes stay outside collection. One server observation can prove an incompatible sample without proving full HA coverage.
- Successful projected P14, P15 and P16 lists now yield completion settings. Partial admission and Node records retain explicit gaps.
  No new read endpoint, permission grant, report-format change, dependency or registration was required. Schema 1 round trips retained
  flags and partial observations. Hidden Nodes and inaccessible control-plane configuration stay unknown. Published source versions and
  the dated version catalogue contract are recorded in the rule references and provenance. Tests use synthetic platform catalogues.
- Ran the repository offline guard under Windows Python 3.14.4 with `kubernetes 37.0.3`, `pytest 9.2.0`, `mccabe 0.7.0`,
  `boto3 1.43.123`, `botocore 1.43.127`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`. A fresh
  `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports before running `pytest.main` on the explicit files
  expanded from this selection. **519 tests passed**, including **32 new cases**. No skips, xfails or warnings were reported.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- Initial tests caught an admission evidence-key collision and legacy assertions that assumed only version settings existed.
  The collision was fixed and the assertions now verify independent version and list-completion evidence. The scoped architecture
  ratchet and dependency check covered 72 files with zero problems. `python -B tools/pci_ledger.py` passed with 676 governed files
  and 111 entries. `python -m pip check` and `git diff --check` passed. No inherited Kubernetes implementation, rule text, templates
  or fixtures were inspected.
- [PCI-10A.11](issues/11-storage.md) is eligible and remains unstarted. Production needs an approved projection and later managed,
  package, registration and report gates. The AWS checkout was preserved, and no live assessment, workflow, deployment, push or merge
  ran. A local revert restores the preceding isolated checkpoint without affecting external state.

## 2026-12-29 · PCI-10A.09

- Resumed isolated `ticket-58` from `bd74d957ac0bba88e0d63cca45f9cf7c1123abc2` with the local `origin/main` tracking ref at
  `c1112d05db200b3b2cd8f92e3795a7f89f138754`. Implementation `8c42920f0788230dccdbd56a35f2ba9c4b476012` adds the seven
  [network rules](../../piarun/rules/kubernetes/network.py), their explicit profiles and declaration parsers, and four synthetic test
  files. Updated [coverage](coverage-v1.md) and [permissions](permissions-v1.md) and added branch-local
  [component](../../docs/pci/ledger/pci10a-kubernetes-network.json) and [test](../../docs/pci/ledger/pci10a-kubernetes-network-tests.json)
  provenance. This local commit records [acceptance](issues/09-network.md).
- Before this slice the projected inventory had no network decisions or affirmative proof that an empty policy list was read.
  The provider now preserves the namespace-specific P06 list-completion observation and marks incomplete network and Namespace projection
  records. The seven rules use authorized projected fields and assess Service exposure, Ingress TLS, ingress and egress selection,
  broad rules, external IPs and LoadBalancer source ranges. Scope and permissions are unchanged. The schema 1 mapper preserves the
  additional inventory setting without a format change. There are no new read endpoints, transport, dependency or registry changes.
- The assessment profile identifies protected namespaces and independently established policy directions. A label-based scope uses
  observed Namespace records from `admission`. Service external IP field semantics use the existing server version observation for
  Kubernetes 1.36/1.37 or independently established profile evidence. Approval of a broad rule binds its namespace, name, direction
  and complete declaration. Explicit controller policies determine optional wildcard, default-route TLS and LoadBalancer range use.
  The scan does not verify actual reachability, traffic rules, cloud load balancers, packet paths, live TLS or certificate contents.
- Ran the repository offline guard under Windows Python 3.14.4 with `kubernetes 37.0.3`, `pytest 9.2.0`, `mccabe 0.7.0`,
  `boto3 1.43.123`, `botocore 1.43.127`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`. A fresh
  `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports before invoking `pytest.main` on the explicit files
  expanded from this selection. **487 tests passed**, including **29 new cases**. No skips, xfails or warnings were reported.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- The scoped architecture ratchet and dependency check covered 59 independent Kubernetes files and reported zero problems after
  reducing two functions' cognitive complexity, removing an extra test parameter and wrapping overlong lines. The nine exposure
  cases also passed after the final formatting correction. `python -B tools/pci_ledger.py` passed with 667 governed files and 109 entries.
  `python -m pip check` and `git diff --check` passed. Verified sources include the official Kubernetes v1.37 API references and the
  v1.36 external-IP deprecation notice. No inherited Kubernetes implementation, rule text, templates or fixtures were inspected.
- [PCI-10A.10](issues/10-cluster.md) is eligible and remains unstarted. Production needs an approved projection and later managed,
  package, registration and report gates. The AWS checkout was preserved, and no live assessment, workflow, deployment, push or merge
  ran. A local revert restores the preceding isolated checkpoint without affecting external state.

## 2026-12-29 · PCI-10A.08

- Resumed isolated `ticket-58` from `b1e8cb12a88e4348f6764f3f20e5c2acbf97e059` with the local `origin/main` tracking ref at
  `c1112d05db200b3b2cd8f92e3795a7f89f138754`. Implementation `60e7802b0e7ed2e002e3fe7c29669602ce2072dc` adds the seven
  [identity and access rules](../../piarun/rules/kubernetes/identity.py) and their profile, RBAC, evidence and token declaration modules.
  The provider identifies returned identity records in incomplete projections. The identity and existing workload rules reuse one
  Pod/template projection reader. Updated [coverage](coverage-v1.md) and [permissions](permissions-v1.md) evidence notes.
  Added three synthetic test files and branch-local [component](../../docs/pci/ledger/pci10a-kubernetes-identity.json) and
  [test](../../docs/pci/ledger/pci10a-kubernetes-identity-tests.json) provenance. This local commit records [acceptance](issues/08-identity.md).
- Before this slice the projected inventory had no identity rule decisions. Profiles now restrict administrative and broad-group grants,
  wildcard, credential-bearing and delegated role declarations, automatic mounts and explicit token projections. Exact approvals use
  the role, subject, binding scope, workload or projected volume as appropriate. Observed resource-wide grants and explicitly classified
  roles are in administrative scope. Aggregate roles use materialized rules, with collection gaps for missing observations. These
  decisions preserve actionable declarations. Effective authorization, admission effects, audience/expiry at issuance and live mounts
  remain unverified. There are no changes to the 24 permissions, transport, result format or registration.
- Ran the repository offline guard under Windows Python 3.14.4 with `kubernetes 37.0.3`, `pytest 9.2.0`, `mccabe 0.7.0`,
  `boto3 1.43.123`, `botocore 1.43.127`, `azure-identity 1.27.1`, `google-auth 2.62.0` and `grpcio 1.85.1`. A fresh
  `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports before invoking `pytest.main` on this selection.
  Python expanded the Kubernetes test pattern into explicit paths. **458 passed**, including **40 new cases**. No skips, xfails or warnings.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- The scoped architecture ratchet and dependency check covered 47 independent Kubernetes source/test files. Three overlong lines from
  the initial check were wrapped. The final gate reported zero problems. `python -B tools/pci_ledger.py` passed with 659 governed files
  and 107 entries. `python -m pip check` and `git diff --check` passed. No inherited Kubernetes implementation, rule text, templates or
  fixtures were inspected. The provenance records link the approved matrix and verified Kubernetes v1.37 API and security references.
- [PCI-10A.09](issues/09-network.md) is eligible and remains unstarted. Production needs the approved upstream projection and later
  managed capability, package, registration and reporting gates. The AWS checkout was preserved, and no live assessment, workflow,
  deployment, push or merge ran. A local revert restores the preceding isolated checkpoint without affecting external state.

## 2026-12-29 · PCI-10A.07

- Resumed isolated `ticket-58` from `33cb8b80fc97b41df02fb50de68c9f1e4e916ed9` with the local `origin/main` tracking ref at
  `c1112d05db200b3b2cd8f92e3795a7f89f138754`. Implementation `9c5b72c7cc28f1eed9d0c581eb12b528e763d4fa` adds `workloads.py`,
  `workload_profile.py`, `workload_rule.py`, `workload_evidence.py`, `isolation.py`, `confinement.py`, `images.py` and `budgets.py`
  under `piarun/rules/kubernetes`. The only provider changes are `pages.py` and `workload_fields.py`, which identify incomplete workload
  projections and distinguish long-lived sidecars. Updated the [coverage](coverage-v1.md) and [evidence](permissions-v1.md) matrices.
  Added `tests/test_pci_10a_workloads.py` and `tests/test_pci_10a_workload_boundaries.py` plus branch-local
  [component](../../docs/pci/ledger/pci10a-kubernetes-workloads.json) and
  [test](../../docs/pci/ledger/pci10a-kubernetes-workloads-tests.json) provenance. This local commit records [acceptance](issues/07-workloads.md).
- Covered all 20 assigned declaration controls using the existing assessment engine. Linux/Windows applicability, scope and field conflicts
  are handled explicitly. The rules preserve evidence from the original Pod or controller without contacting a registry or reading raw
  workload content. All 24 read-only grants and the other 27 controls remain in place. The independent reviewer gate remains separate.
- Ran the repository offline guard under Python 3.14.4 on Windows with `kubernetes 37.0.3`, `pytest 9.2.0` and `mccabe 0.7.0`.
  A fresh `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports before invoking `pytest.main`.
  **418 passed**, including 69 new cases. No skips, xfails or warnings were reported.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_exceptions.py tests/contract/test_ledger.py tests/test_offline.py
  ```

  PowerShell expanded `tests/test_pci_10a_*.py` before starting Python. The initial wider selection included `tests/contract/test_engine.py`,
  whose legacy bridge import was correctly blocked. The approved independent tests exercise the engine directly. Two test imports were
  wrapped to meet the line limit. The scoped architecture ratchet and import checks passed for 38 files. `python -B tools/pci_ledger.py`
  passed with 653 governed files and 105 entries. `python -m pip check` and `git diff --check` passed. No inherited Kubernetes source,
  fixtures or rule text were inspected. Full-tree gates that read inherited Kubernetes material stayed outside this session.
- [PCI-10A.08](issues/08-identity.md) is eligible and remains unstarted. Production requires the authorized upstream projection and later
  managed capability, packaging, registration and report gates. Kubernetes 1.38 is unverified. A local revert restores the preceding
  implementation. The AWS worktree remained separate. No live assessment, workflow, deployment, push or merge ran.

## 2026-12-29 · PCI-10A.06

- Resumed isolated `ticket-58` from `f0bdf5595a08c9dcbf4681b615a35800e6672243`, with `origin/main` at
  `feb7b9a9d2f1c786afc2828cf4976bbd592a7ff9`. Implementation `99b9ecf0c963d49c87efccf699da3c43ae98ed53` adds
  `provider.py`, `projection.py`, `pages.py`, `collection_stream.py`, `normalize.py`, `resource_fields.py`, `workload_fields.py`,
  `cluster_version.py` and `responses.py` under `piarun/providers/kubernetes`. `discovery.py` reuses the bounded response reader.
  Added `tests/test_pci_10a_collection.py` and `tests/test_pci_10a_collection_boundaries.py`, and the branch-local
  [component](../../docs/pci/ledger/pci10a-kubernetes-collection.json) and
  [test](../../docs/pci/ledger/pci10a-kubernetes-collection-tests.json) ledger entries. The following local commit records
  [ticket acceptance](issues/06-collection.md). AWS remains in its separate worktree.
- The approved 21 resource list routes yield typed and scope-stable inventory when a trusted read-side projection is supplied.
  RBAC alone permits response fields that could include credentials or raw workload contents. The adapter limits native SDK reads to
  the approved discovery and version endpoints and emits explicit gaps when a safe projection is unavailable. The 24 grants, 47 controls,
  shared interfaces, SDK pin and package configuration are preserved. Independent provenance uses approved planning, official Kubernetes
  documentation and previously accepted Piarun code. Reviewer signoff belongs to the later provenance gate.
- Reused the isolated Python 3.14.4 environment on Windows with `kubernetes 37.0.3`, `pytest 9.2.0` and `mccabe 0.7.0`.
  The repository offline guard and a fresh `python -B -` process rejecting `ScoutSuite` and `piarun.providers.aws` imports ran
  `pytest.main` with this selection. **335 tests passed**, including 21 new cases. No skips, xfails or warnings were reported.
  The run exercised contracts and guards without measuring unrelated providers' rule coverage.

  ```text
  -q --tb=short tests/test_pci_10a_*.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_ledger.py tests/test_offline.py
  ```

  PowerShell expanded `tests/test_pci_10a_*.py` before starting Python. Scoped architecture ratchet and import-boundary checks passed for
  28 independent Kubernetes files and tests, including the 200-line new-source limit. `python -B tools/pci_ledger.py` passed with
  645 governed files and 103 entries. `python -m pip check` and `git diff --check` passed. The first runs identified two functions over
  the cognitive limit, a test checking a code as exception text, and missing ledger entries. All were resolved before committing.
  Whole-tree source checks that would read inherited Kubernetes material stayed outside this session.
- [PCI-10A.07](issues/07-workloads.md) is eligible for offline work. Cluster deployments still require an approved upstream projection and
  separate validation of effective RBAC and managed compatibility. No live assessment, GitHub Actions, workload rules, deployment, push
  or merge ran. A local revert restores the preceding isolated checkpoint without changing external state.

## 2026-12-29 · PCI-10A.05

- Resumed the isolated `ticket-58` worktree from `fb299270a1ed31dd38a1b6a48bbe89ba4b2ad45e`. Verified `origin/main` on GitHub at
  `feb7b9a9d2f1c786afc2828cf4976bbd592a7ff9`. The AWS checkout was outside the change scope. Implementation commit
  `6ffd96d9d57ac96e07c435b062faaf3a266b8b0d`. The following local commit records [ticket acceptance](issues/05-rbac.md).
- Added the [Kubernetes manifest](rbac/kspm-read-only.yaml) and [operation allowlist](../../piarun/providers/kubernetes/rbac.py). The
  existing [authenticated transport](../../piarun/providers/kubernetes/transport.py) enforces the route before sending credentials,
  and [discovery](../../piarun/providers/kubernetes/discovery.py) reuses the stable path builder. The two roles match the approved 24
  matrix rows with 13 scoped namespace lists, eight cluster lists and ten exact non-resource URLs. No binding objects are included.
  A denied discovery request remains a gap. Actual resource evidence requires the later safe read-side projection.
- Added [matrix](../../tests/test_pci_10a_rbac_manifest.py) and [transport](../../tests/test_pci_10a_rbac_transport.py) tests and moved the
  existing authentication transport checks to the approved `/version` route while preserving their checks. Added branch-local
  [component](../../docs/pci/ledger/pci10a-kubernetes-rbac.json) and [test](../../docs/pci/ledger/pci10a-kubernetes-rbac-tests.json) provenance.
  Reused the shared session and official Kubernetes RBAC and API references without inspecting inherited Kubernetes material. This slice
  implements least privilege, explicit coverage gaps and recorded provenance under the [programme charter](../pci-programme/spec.md).
- Reused the isolated PCI-10A.03 Python 3.14.4 Windows environment, pinned SDK 37.0.3 and the repository offline guard. A fresh
  `python -B -` process rejected `ScoutSuite` and `piarun.providers.aws` imports before invoking `pytest.main` with the arguments below.
  **314 tests passed**, including 72 new cases. No tests skipped, xfailed or emitted warnings. `python -m pip check` passed.

  ```text
  -q --tb=short tests/test_pci_10a_rbac_manifest.py tests/test_pci_10a_rbac_transport.py tests/test_pci_10a_discovery.py tests/test_pci_10a_discovery_boundaries.py tests/test_pci_10a_auth_config.py tests/test_pci_10a_auth_transport.py tests/test_pci_10a_auth_lifecycle.py tests/test_pci_10a_contract.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- Scoped architecture metrics, Python line lengths and import checks passed for all seven affected Python files.
  `python -B tools/pci_ledger.py` passed with 636 governed files and 101 entries. `git diff --check` passed. The initial focused run
  used a generic synthetic TLS failure whose wrapping differed from an SDK connector error, and the manifest test exceeded the
  cognitive limit. The final run uses the correct mocked failure and flattened test traversal. Whole-tree source checks that would read
  inherited Kubernetes material stayed outside this session.
- [PCI-10A.06](issues/06-collection.md) is eligible. Ticket 06 owns actual resource collection, namespace selection and safe field
  projection. Live authorization and existing grants for a given identity remain outside this offline proof. Rollback is a local revert.
  No manifest deployment, live assessment, cloud API, GitHub Actions, push or merge ran.

## 2026-12-29 · PCI-10A.04

- Resumed the isolated `ticket-58` worktree from `29db69114caf7a3a97e235fd0df43a38af6e9945`. Verified `origin/main` on GitHub at
  `feb7b9a9d2f1c786afc2828cf4976bbd592a7ff9`. The AWS checkout was outside the change scope. Implementation commit
  `0329fbe6197929d5cf2a1c5faea7a8852e841ada`. The following local commit records [ticket acceptance](issues/04-discovery.md).
- Added [discovery](../../piarun/providers/kubernetes/discovery.py), [wire projections](../../piarun/providers/kubernetes/discovery_formats.py),
  [capability states](../../piarun/providers/kubernetes/capabilities.py), synthetic [format](../../tests/test_pci_10a_discovery.py) and
  [boundary](../../tests/test_pci_10a_discovery_boundaries.py) tests, and [component](../../docs/pci/ledger/pci10a-kubernetes-discovery.json)
  and [test](../../docs/pci/ledger/pci10a-kubernetes-discovery-tests.json) provenance. Uses the pinned `kubernetes==37.0.3` session.
- Negotiates aggregated v2 and the approved legacy stable-v1 discovery paths. Capability states distinguish available, absent,
  unsupported, denied and failed evidence. Advertised verbs are descriptive. A missing required API, stale discovery without a usable
  fallback or malformed response remains incomplete. The 16 MiB per-response bound fails explicitly. Only existing discovery permissions
  are used. This slice implements independent behavior and provenance under the [programme charter](../pci-programme/spec.md).
- Reused the isolated PCI-10A.03 Python 3.14.4 Windows environment, pinned SDK 37.0.3 and the repository offline guard. A fresh
  import finder rejected `ScoutSuite` and `piarun.providers.aws` before `pytest.main` ran with these arguments. **242 passed**, including
  25 new cases. No tests skipped, xfailed or emitted warnings. Python `pip check` found no broken requirements.

  ```text
  -q --tb=short tests/test_pci_10a_discovery.py tests/test_pci_10a_discovery_boundaries.py tests/test_pci_10a_auth_config.py tests/test_pci_10a_auth_transport.py tests/test_pci_10a_auth_lifecycle.py tests/test_pci_10a_contract.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- Scoped architecture metrics, Python line lengths and import checks passed for the five new Python files. `python -B tools/pci_ledger.py`
  passed with 635 governed files and 99 entries. Matched all 21 resource/scope pairs and seven exact fallback paths to the permissions
  matrix. Whole-tree source checks that would read inherited Kubernetes material stayed outside this session. Independently authored
  from the approved planning, shared session and official documentation linked in the ticket. Rollback is a local revert.
- [PCI-10A.05](issues/05-rbac.md) is eligible. Ticket 05 owns the RBAC contract, ticket 06 owns resource collection, and ticket 12 owns
  managed runtime compatibility. No live assessment, cloud or credential discovery, deployment, GitHub Actions, push or merge ran.
  The AWS Independence Gate and the separate default-switch approval remain in force.

## 2026-12-29 · PCI-10A.03

- Resumed `ticket-58` from `18044491b08f7d3e23e219dbb64decac73659996`. Verified `origin/main` at
  `97d6e9bec538853ad880db917999329d97eb813d` without changing the concurrent AWS worktree or reconciling the branch. Implementation commit
  `9c07db5bbf74a08ef09a47ccd1d84a109f9640b7`. The following local commit records [ticket acceptance](issues/03-auth.md).
- Added the [Kubernetes authentication and session package](../../piarun/providers/kubernetes/), synthetic [configuration](../../tests/test_pci_10a_auth_config.py),
  [transport](../../tests/test_pci_10a_auth_transport.py) and [lifecycle](../../tests/test_pci_10a_auth_lifecycle.py) tests, and new
  branch-local [component](../../docs/pci/ledger/pci10a-kubernetes-auth.json) and [test](../../docs/pci/ledger/pci10a-kubernetes-auth-tests.json)
  ledgers. Reconciliation of provenance with current `main` remains a later integration step. This slice implements independent behavior,
  compatibility and recorded provenance under the [programme charter](../pci-programme/spec.md). Rollback is a local revert.
- Authentication binds a caller-assigned cluster account to an explicit context and pinned HTTPS origin. The provider accepts approved
  inline kubeconfig or explicit static bearer/certificate credentials with an explicit CA. File references, exec/plugin auth, cloud
  helpers, TLS bypass and ambient discovery are rejected. Initialization is entirely local. Reads use bounded, run-scoped clients and
  sanitized diagnostics. SDK close cancels and drains active work. Temporary client-key files are removed before the client is yielded.
- **Local SDK setup.** Used a dedicated Python 3.14.4 Windows AMD64 virtual environment. Installed published wheels with
  `--isolated --disable-pip-version-check --no-input --only-binary=:all: --index-url https://pypi.org/simple`. Requested
  `kubernetes==37.0.3`, `python-dateutil==2.9.0.post0`, `pytest==9.2.0`, `pytest-cov==7.1.0`, `mccabe==0.7.0`,
  `boto3==1.43.123`, `azure-identity==1.27.1`, `google-auth==2.62.0` and `grpcio==1.85.1`. The relevant resolved additions were
  `aiohttp==3.14.5`, `aiohttp-retry==2.9.1`, `PyYAML==6.0.5`, `cryptography==51.0.1` for the synthetic certificate tests and
  `botocore==1.43.127` for the guard. `python -m pip check` passed. This is an isolated development environment, with packaging and
  the licence/advisory assessment of the final distribution deferred. The earlier Python/dateutil constraints and SDK pin still apply.
- **Offline test selection.** 217 passed, including 59 new cases. Ran the selection below under the repository offline guard, using
  `python -B -` to install a fresh import finder rejecting `ScoutSuite` and `piarun.providers.aws` before calling `pytest.main` with
  these arguments. No tests skipped, xfailed or emitted warnings. The coverage footer reflects fixture catalog validation only.

  ```text
  -q --tb=short tests/test_pci_10a_auth_config.py tests/test_pci_10a_auth_transport.py tests/test_pci_10a_auth_lifecycle.py tests/test_pci_10a_contract.py tests/contract/test_parts.py tests/contract/test_model.py tests/contract/test_evidence.py tests/contract/test_ledger.py tests/test_offline.py
  ```

- **Quality and provenance.** The architecture ratchet, import boundary check and 127-character check passed for all eight added Python
  files. The first run identified an overlong test line and six test parameters. Both were corrected. `python -B tools/pci_ledger.py`
  passed with 632 governed files and 97 entries. `git diff --check` passed. Whole-tree source checks that would read inherited
  Kubernetes material were kept outside this session. Codex used the approved Piarun contracts, official kubeconfig and authentication
  documentation, and the tag `v37.0.3` async SDK interface. No inherited Kubernetes implementation or reviewer source notes were read.
- **Remaining gates.** Ticket 04 may start with this session boundary. The 47 controls and 24 grants are unchanged planning requirements.
  Verify actual discovery and collection separately. Static opaque credentials without local expiry depend on API authentication.
  Verify live identity and managed compatibility only under the later approved gates. A hard exit during temporary TLS-file setup
  remains a host-side residual risk. Distribution, compatibility integration, the AWS Independence Gate and the default switch remain
  separate. No live assessment, deployment or CI ran. No push or merge.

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
