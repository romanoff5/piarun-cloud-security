# PCI-09A isolated foundation review

[Programme charter](../pci-programme/spec.md) · [Owner approval PCI-09A-01](authorization.md) ·
[Foundation contract](foundation-requirements.md) · [Operation receipt](foundation-operations.md)

Worktree `../piarun-cloud-security-ticket-50` relative to the primary checkout. Branch `ticket-50`, base `e8628361d18d695f79fffd79279198f7bb246c51`.
The plan is `4ab6f8e46`, the owner amendments `9516ce065`, initial characterization `78da2baa4`, checked compatibility and
SDK evidence `af9e156cf`, isolated implementation `750dcffe9`, and reviewed transport head `bd1c76f74`. Each change is local and reversible. Revert the affected
commit to remove it. The legacy runtime, shared production files, existing SDK pins, AWS and Kubernetes paths are unchanged.

The approved amendments are in [AGENTS.md](../../AGENTS.md), the [decision log](../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#azure-workstream-decision),
the [PCI roadmap](../pci-01r/spec.md) and parent tickets [49](../pci-01r/issues/49-aws-gate.md),
[50](../pci-01r/issues/50-azure-foundation.md), [51](../pci-01r/issues/51-azure-collectors-1.md),
[52](../pci-01r/issues/52-azure-collectors-2.md) and [53](../pci-01r/issues/53-azure-rules.md). Their formal dependencies
were preserved. Formal ticket closure still needs the required repo gates. Ticket 49 remains mandatory for parent 50
acceptance, integration and any default switch.

## Child results

| Child | Isolated outcome | Evidence and remaining boundary |
| --- | --- | --- |
| [01](issues/01-provenance-architecture.md) | Verified | All 228 Azure provider/template paths accounted for. Nine mixed paths retain their attribution. Shared model, engine and run contracts reused. Preserve uncertain mixed symbols pending per-service disposition. Independent implementation and tests have their own ledger. |
| [02](issues/02-coverage-requirements.md) | Verified for requirements | 81 historical IDs, values for argument-bearing variants, four stored profiles, relevant MCSB v1 targets, read evidence and proposed levels are recorded. Rule authorship, per-service API verification and exception migration belong to later tickets. |
| [03](issues/03-legacy-characterization.md) | Validated for the compatibility baseline | Six credential routes, requested and visible subscription selection, Azure update/replay behavior, pinned storage evidence and exception IDs, both generated file formats and rendered HTML. The stored fixture is a synthetic receipt. Archived Azure report inputs were unavailable locally and remain pending for broader historical acceptance. |
| [04](issues/04-sdk-api-foundation.md) | Azure Public foundation pins validated | Fresh Azure-only Windows Python 3.14.4 environment from verified cached wheels, SDK interface checks, operation-specific permissions and `pip check`. Combined GCP-backed baseline and later service SDKs have separate gates. |
| [05](issues/05-explicit-authentication.md) | Implemented and validated offline | CLI, principal, supplied stream and named-scope VM managed identity use explicit options. Password and device-code stay on the compatibility route. Later cloud/host modes and live auth are unverified. |
| [06](issues/06-subscription-discovery.md) | Implemented and validated offline | Exact account and tenant validation, typed gaps, order and casing stability, disabled scope and 13,000-record synthetic pagination. All-visible discovery requires a tenant-bound credential. Graph and management groups are unavailable in this slice. |
| [07](issues/07-collection-runtime.md) | Implemented and validated offline | Stable read operations and a bounded Azure-owned transport, using typed Piarun gaps and lifecycle. Verified continuation validation, denial, partial reads, throttling, bounded responses, no ambient proxy/redirects and cancellation with mocks. Live endpoint behavior and other continuation shapes remain unverified. |

## Validation and review

| Check | Result |
| --- | --- |
| Replacement suite in the pinned Azure-only venv | 37 passed and 57 subtests passed. The repo's `OfflineGuard(required_providers=("azure",))` was installed before collecting the five Azure foundation modules, with no violations. This was an additional Azure SDK test environment. |
| Replacement and compatibility under the default repo guard | 67 passed and 57 subtests passed. The local pre-existing `dateutil` deprecation warning remains. |
| Focused legacy Azure under the default guard | 30 passed. Includes auth, Azure preservation, report formats, stable finding/exception ID, old report/update/replay behavior and dependency drift. |
| Legacy Azure browser smoke | Passed. A guarded synthetic report was opened in the existing offline Chromium. The Azure storage template displayed a markup-shaped name as text. No external requests or page errors. |
| Wider schema/SDK baseline | Blocked by `ModuleNotFoundError: No module named 'pkg_resources'` from the locally installed GCP KMS SDK. Independently reproduced on the unchanged base, with exact affected test suites and results in [environment evidence](foundation-environment.md). The ticket branch compatibility selection including AWS and GCP format cases had 31 passed and one failed GCP case. |
| Provenance and architecture | Ledger (731 governed paths), import boundaries, inherited-lines check and architecture ratchet (1,704 files) passed. The inherited-line gate emitted existing invalid-escape warnings and reported zero problems. Python 3.11 syntax parses. Runtime tests used Python 3.14.4 only. |
| Outside the review boundary | Full cross-provider gate, live cloud calls, Actions, production wheel/profile builds, deployment, adapter switch and collector tests were not run. |

The implementation author worked in a separate clean workspace from the requirements, glossary and owned model/provider
contracts, with no access to the inherited Azure code or tests. An independent reviewer examined the compatibility evidence,
implementation and concrete transport. Review corrected the local template history, verified mutually exclusive report format
files and scoped HTML, and identified tenant-wide managed-identity proof, double cancellation, case-only duplicates, transport
destination validation, opaque cursor encoding and retry accounting defects. The implementation and tests cover those
corrections. The independent re-review found no remaining blocker in the isolated foundation. The
[legacy ledger](../../docs/pci/ledger/pci09a-legacy-azure-foundation.json) records the reviewer-side exposure separately.

## Changed files

- Azure runtime in `piarun/providers/azure/`: `__init__.py`, `credentials.py`, `evidence.py`, `http.py`, `manifest.py`,
  `operations.py`, `options.py`, `request.py`, `selection.py` and `transport.py`.
- Independent support and tests in `tests/contract/`: `azure_foundation_support.py` and
  `test_azure_foundation_{http,lifecycle,operations,options,selection}.py`. Reviewer tests in
  `tests/test_pci09a_azure_compatibility.py` with `tests/data/characterization/azure-foundation.json`.
- Ledger files in `docs/pci/ledger/`: `pci09a-{credential,foundation-contracts,legacy-azure-foundation,read-boundary,subscription}.json`.
  The remaining changes are phase evidence, child ticket statuses and the modernization log.

## Collector boundary

The isolated contracts and receipts can be reviewed as the dependency for PCI-09A.08–19. Collector implementation is stopped at
this review boundary. Per-collector stable APIs, permissions, SDK response models, actionable evidence and scoped denials
remain their own acceptance criteria. The cross-provider test environment must be resolved separately. Owner decisions remain
for compatibility duration, legacy password retirement or a cancellable device-code route, added permission/cloud capabilities,
any preview-only API and eventual integration or switch. None is needed to evaluate this isolated foundation.
