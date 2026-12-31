# PCI-09A foundation start

[Programme charter](../pci-programme/spec.md) · [Owner authorization](authorization.md) · [Execution plan](execution.md)

Worktree `ticket-50`, reviewed base `e8628361d18d695f79fffd79279198f7bb246c51`, planning commit `4ab6f8e46`,
authorization commit `9516ce065`.
This is the initial foundation slice. It applies the approved governance exception and adds compatibility evidence; the independent
adapter and the operation manifests still need their own acceptance. The stable route and all runtime dependencies stay at the base.

## 01 — Provenance and contract handoff

| Local delta in a mixed Azure area | Evidence and disposition |
| --- | --- |
| SQL facade normalization helper and updated SDK call wiring | `32356b3c4` adds `_normalize_sql` and migrates operations inside the existing facade. Preserve normalized ARM shape and SDK boundary outcomes verified by the owned `d9fbb9cc1` tests. Treat the inherited facade as mixed. Review the standalone helper's authorship and reuse suitability before moving it. |
| SQL alert parsing | `7ef15652e` and `9798a2650` repair empty alert destination handling in historical database and server resource paths. Keep the independently recorded regression. Future requirements describe the observable distinction between missing routing data and no configured routes. |
| Storage and Security Center facade changes | `d77175094` contains Python 3.14 compatibility edits. Keep the supported behavior and preserve mixed status pending symbol-level review. |
| Report and Azure profile changes | `c41c308ed` adjusted three Handlebars paths, `90404c51d` changed the subscription menu, and `f0f8ca491` repaired the Azure CIS profile. Preserve compatible selection and navigation with the existing historical report path. |

The [foundation requirements](foundation-requirements.md) are ready for a separate author once 03–04 are accepted. The reviewer
read inherited authentication and account selection code and produced the compatibility tests. That implementation and test
expression stay outside the independent writer's input. Record the writer's sources, exposure and later reviewer in the ledger.
Further review of mixed symbols and exact MCSB control mappings (02) remain open.

## 03 — Observed legacy behavior

- The six CLI selections are mutually exclusive. Explicit CLI uses the CLI credential, browser uses device code, user uses
  password, provided principal inputs and explicit auth file select the client-secret credential, and MSI selects managed identity.
  The auth file supplies the tenant in that route. Programmatic execution reports absent required inputs. Credential construction
  and the ARM token request are replaced with mocks in the new suite. This does not verify actual token issuance.
- The legacy ARM facade selects the first visible subscription when none is requested, supports explicit and all-visible
  selection, and rejects an inaccessible requested subscription or empty visibility. The intended independent route preserves
  explicit identity and proposes rejecting implicit first-subscription selection.
- Existing guarded Azure tests show that updates retain collection gaps and reports without earlier status become unknown. The
  pinned legacy Azure replay case returns an unsupported result and preserves the report. Historical exception migration and
  Azure HTML compatibility evidence need separate fixtures before full ticket acceptance.

## 04 — Dependency evidence

The existing local Windows Python 3.14.4 environment has `pytest 9.0.3`, `azure-identity 1.5.0`, `msgraph-core 0.2.2`,
`azure-mgmt-resource 15.0.0`, `azure-mgmt-storage 17.0.0`, `azure-mgmt-sql 1.0.0`, `google-cloud-kms 1.3.0` and
`setuptools 84.2.1`. The branch declares `azure-identity 1.27.1` and `azure-mgmt-sql 4.0.0`. Keep the patched Identity pin:
the compatibility tests substitute credential constructors and do not certify the older installed SDK. The combined M11 and
full schema selections are blocked by the installed GCP KMS model's missing `pkg_resources`. Leave the AWS and GCP dependencies
alone. Obtain an Azure-owned offline wheel set with the declared secure pins and a compatible cross-provider test environment before
claiming a resolved matrix. This slice performs no package downloads, installs or cloud calls.

## Checks and rollback

- Guarded `python -B -m pytest -q -p no:cacheprovider --tb=short` against
  `tests/test_pci09a_legacy_azure_foundation.py`, `tests/test_azure_provider.py`, the Azure
  `test_deferred_provider_source_rules_and_assets_are_unchanged` case, `test_deferred_azure_gcp_dependency_constraints_are_unchanged`,
  and `test_an_older_report_without_status_is_unknown`, `test_azure_gaps_survive_an_update`,
  `test_a_replay_that_is_not_supported_fails_and_changes_nothing` in `tests/test_pci02a_earlier_reports.py`.
  **22 passed**, with one existing `dateutil` deprecation warning. The broader attempt is recorded above as blocked.
- `python -B tools/pci_ledger.py`, `python -B tools/pci_boundaries.py` and `python -B tools/pci_inherited_lines.py` passed.
  The inherited-lines check found zero changed production files and emitted legacy invalid-escape warnings.
  `python -B tools/architecture_ratchet.py` passed in the existing isolated Python 3.14.4 tool environment with `mccabe==0.7.0`
  (1,687 files, zero problems).
- Revert the foundation slice to remove its reviewer tests and handoff. The compatibility implementation and saved reports are
  independent of the tests. Integration into `main` and default switch remain gated by ticket 49.
