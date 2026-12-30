# PCI-10A Kubernetes architecture

[PCI-10A.01](issues/01-architecture.md) implements the [programme charter](../pci-programme/spec.md) requirements for independently
specified behavior, compatibility, incremental replacement and recorded provenance. Paths and contracts below are verified at
`4d6d61a6f5e9270e6757023286660ea234507957`.

## Verified contracts

| Boundary | Source and behavior | Test evidence |
|---|---|---|
| Provider | [`Provider` and `Selection`](../../piarun/providers/contract.py) expose a service-to-permission map and an async stream of `Resource`, `Setting` and `Gap`. Selection, in-flight request bounds, failure isolation, cancellation and early close are provider obligations. | [`provider_suite.py`](../../tests/contract/provider_suite.py), [`test_parts.py`](../../tests/contract/test_parts.py). |
| Identity and inventory | [`Place` and `ResourceRef`](../../piarun/model/place.py) carry account, service, Region, kind, ID and enclosing path. [`Inventory.of`](../../piarun/model/inventory.py) orders stream output, checks duplicate references and distinguishes absent values with and without gaps. [`Resource`, `Setting`, `Gap`](../../piarun/model/collected.py) represent immutable observations, account settings and collection limitations. Gap scope is service/Region or account-wide. | [`test_model.py`](../../tests/contract/test_model.py), [KSPM contract test](../../tests/test_pci_10a_contract.py). |
| Authentication and runtime | The live entry point [`ScoutSuite/__main__.py`](../../ScoutSuite/__main__.py) obtains credentials through the [authentication factory](../../ScoutSuite/providers/base/authentication_strategy_factory.py) before creating a provider. The [runtime bridge](../../ScoutSuite/bridge/run_context.py) exposes [`RunContext`](../../piarun/providers/run_context.py) for legacy orchestration and per-run lifecycle. The independent provider protocol takes a selection and concurrency limit, with no legacy authentication or context dependency. | Provider checks cover cancellation and stream closure. [`tests/offline.py`](../../tests/offline.py) and [root pytest configuration](../../conftest.py) guard network, process and credential access. |
| Assessment Engine and rule evaluation | [`Engine.evaluate`](../../piarun/engine/contract.py) takes an account, inventory and rules. [`AssessmentEngine`](../../piarun/engine/evaluation.py) selects subjects by service/kind, attaches service gaps, and records rule errors as unknown with an exception class. [`Rule`](../../piarun/rules/contract.py) makes cross-service evidence gaps an explicit responsibility of the rule. | [`test_parts.py`](../../tests/contract/test_parts.py), [`test_engine.py`](../../tests/contract/test_engine.py). |
| Evidence and findings | [`CheckedItem`, `Evidence`, `Finding`](../../piarun/model/finding.py) carry observed values, source and outcome. Finding status and [`Results.is_complete`](../../piarun/model/results.py) are derived. [`EvidenceWalk`](../../piarun/engine/evidence.py) walks inventory paths. Existing scanner policy lookup and evidence presentation belong to the [legacy evidence bridge](../../ScoutSuite/bridge/evidence.py) and [policy lookup](../../ScoutSuite/core/rule_evidence.py). | [`test_evidence.py`](../../tests/contract/test_evidence.py), [KSPM contract test](../../tests/test_pci_10a_contract.py). |
| Saved results and reports | [`Report.write`](../../piarun/report/contract.py) defines offline writing from `Results`. [`schema_1.py`](../../piarun/contracts/schema_1.py) maps typed results, issues and carried fields. [`javascript.py`](../../piarun/contracts/javascript.py) and [`sqlite.py`](../../piarun/contracts/sqlite.py) provide data-only codecs. The live scanner writes through [`ScoutReport`](../../ScoutSuite/output/html.py). Historical schema 0 restoration lives in the existing scanner path described in the [external contracts](../../docs/pci/EXTERNAL-CONTRACTS.md) and exercised by [`test_history.py`](../../tests/contract/test_history.py). The typed schema 1 decoder rejects schema 0. | [`test_mapping_accounts.py`](../../tests/contract/test_mapping_accounts.py), [`test_results_files.py`](../../tests/contract/test_results_files.py), [KSPM contract test](../../tests/test_pci_10a_contract.py). |
| Registration and CLI | [`pyproject.toml`](../../pyproject.toml) registers `scout` and `scout-report` under `ScoutSuite`. The [CLI parser](../../ScoutSuite/core/cli_parser.py) and [provider registry](../../ScoutSuite/providers/__init__.py) own provider selection. The [collection and evaluation bridge](../../ScoutSuite/bridge/run.py) converts the scanner tree and invokes `AssessmentEngine`. There is no independent `piarun` scanner entry point or provider registry at this base. | [External contracts](../../docs/pci/EXTERNAL-CONTRACTS.md) record the CLI and persistent identifiers. [`test_schema.py`](../../tests/contract/test_schema.py) exercises the scanner-to-results path. |
| Distribution | [`pyproject.toml`](../../pyproject.toml) packages `ScoutSuite*` and `piarun*`, with dependencies read from [`requirements.txt`](../../requirements.txt), which already lists `kubernetes`. [`MANIFEST.in`](../../MANIFEST.in), [`requirements-core.txt`](../../requirements-core.txt), [`requirements-aws.txt`](../../requirements-aws.txt) and [`aws-core-py314.lock`](../../constraints/aws-core-py314.lock) are packaging/dependency boundaries and potential AWS conflicts. The presence of a dependency in the compatibility manifest establishes neither a KSPM pin nor inclusion in AWS-only artefacts. | [`verify_distribution.py`](../../tools/verify_distribution.py), [ticket 48](../pci-01r/issues/48-two-distributions.md), [ticket 49](../pci-01r/issues/49-aws-gate.md). |
| Quality and independence | [`pci_boundaries.py`](../../tools/pci_boundaries.py) permits SDK imports under `providers` and forbids `piarun` imports from ScoutSuite outside the bridge. [`architecture_ratchet.py`](../../tools/architecture_ratchet.py), [`pci_inherited_lines.py`](../../tools/pci_inherited_lines.py), and the [provenance ledger](../../docs/pci/PROVENANCE-GOVERNANCE.md) guard complexity, inherited source and provenance. The layer check permits imports within `providers`, so Kubernetes-to-AWS independence needs its own check. | [`test_architecture_ratchet.py`](../../tests/test_architecture_ratchet.py), [`test_ledger.py`](../../tests/contract/test_ledger.py), [offline workflow](../../.github/workflows/offline.yml). |

The test paths above identify existing evidence and later integration gates. The [progress record](progress.md) identifies checks run for this slice.

## Provider-specific design and ownership

| Proposed path | Responsibility |
|---|---|
| `piarun/providers/kubernetes/provider.py` | Implement `Provider`. Bind one authenticated cluster session to the whole collection, plan selected services and bound work. Yield shared model objects. |
| `piarun/providers/kubernetes/session.py` | Explicit cluster identity, trusted authentication configuration and run-scoped client lifecycle. Own the SDK client or accept an injected test client. Keep SDK operations and types inside the provider package. |
| `piarun/providers/kubernetes/discovery.py` | Read discovery through the session. Return typed capability records keyed by API group and resource, with the selected served version, scope and supported verbs. Represent absent, denied and failed discovery separately. |
| `piarun/providers/kubernetes/collection.py` and `normalization.py` | Perform allowlisted operations with bounded pagination through the session. At the SDK boundary, project responses to typed, provider-local observations, then normalize allowlisted fields into `Resource`/`Setting`, with `Gap` for omissions. Split by resource family as needed by the ratchet. |
| `piarun/rules/kubernetes/` | Own assessment definitions and their evidence sources. Use the existing rule loader/contract and model. Keep rule definitions out of the adapter and SDK interactions out of rules. |
| `tests/test_pci_10a_contract.py` and later KSPM-specific tests | Own independent synthetic examples. Exercise real shared contracts without creating a runtime, provider registration or reference to another provider adapter. |

The future scanner composition layer hands `Selection` and the run's concurrency budget to the adapter, builds `Inventory` from the stream,
and passes inventory and rules to `AssessmentEngine`. The owning orchestration layer prepares `Results` and calls the existing report path.
Provider code depends on the common provider contract and `model`; rules depend on `model`; the engine depends on `model` and `rules`;
reporting depends on `model` and `contracts`. The compatibility bridge stays on the `ScoutSuite` side as required by
[ADR 1](../../docs/adr/0001-separate-package-with-a-bridge.md). No code in these proposed packages depends on AWS, ScoutSuite, or the CLI.

### Cluster identity and collection lifecycle

- One explicitly selected cluster is one account. Use a stable, explicitly supplied cluster identifier as `Place.account`, bound to the selected
  cluster/session. A context alias or display name alone is insufficient because it can be renamed or reused for another cluster. Ticket 03
  must specify the binding and mismatch handling, and ticket 14 must verify historical account identity and comparison behavior.
- Use `GLOBAL` for both cluster-scoped and namespaced objects. Use an allowlisted, version-independent API group/resource kind and use the
  namespace in `ResourceRef.within` for namespaced objects. Keep the original API name as the ID and preserve namespace, API version and object
  UID as separate observed fields when relevant. The UID distinguishes deletion/recreation at the same path. Reserve identity scopes and test
  dotted names, same-name objects, and collisions before publishing item paths or mapping historical exceptions.
- The session owns transport cleanup and uses verified TLS with explicit trust and credentials. A kubeconfig can point to local files or invoke
  credential plugins, risking file disclosure or command execution. Use explicitly selected trusted configuration and keep ambient credentials,
  implicit plugin execution, raw errors and cross-cluster client caching out of the adapter. A synchronous SDK call wrapped in a cancellable
  await is insufficient to satisfy the provider contract: ticket 03 must prove bounded request lifetimes and close/drain semantics before use.
- Negotiate from supported stable discovery APIs, recording group, resource, version, scope and verbs. Discovery advertises API capabilities.
  Read permission comes from the operation's response. Prefer the approved stable version per resource, and list each logical resource once.
  Treat unavailable optional APIs as inapplicable only where the coverage matrix defines that applicability and discovery confirms absence.
  A required missing API is `UNSUPPORTED`; denied reads are `DENIED`; failed discovery/requests or unusable responses are `FAILED`; retained
  observations with an incomplete page or scope are `PARTIAL`. Scoped reason codes and operation identifiers distinguish causes without SDK text.
- Continue until the server returns no continuation token. If continuation expires, restart a bounded enumeration from the beginning or keep
  the usable pages with a `PARTIAL` gap. Mixing snapshots can miss newly changed resources, duplicate identities or hide a finding. Any safety
  cap must surface as a gap. Keep unaffected services and observed flagged items. Reject silent path collisions, missing required fields, and
  accidental secret-bearing payloads. Scope a gap to its service and retain the operation and cause. Test cancellation and closure separately
  from collection errors. Record Kubernetes-managed observations separately from managed-cloud control-plane evidence.

### Assessment and saved evidence

Pod and Namespace pages declare either all label keys or a set of keys covered by the projection. Unspecified coverage proves no keys.
Covered but omitted keys are known absent. A returned key outside the declared coverage invalidates the item. Network and admission
selectors preserve unknown coverage unless a covered requirement already makes the conjunction false.

Rules decide from normalized observations and record `CheckedItem` evidence with source and observed attributes. For evidence required from
another service, its gap must make the item unknown and any emitted finding gap must belong to the finding's service. The engine already adds
local service and account gaps. Unreadable inventory can hide an insecure resource, so report incompleteness independently of the flagged count.
Keep resource name, group/resource, namespace, UID and observed settings when relevant, with no secrets, token values or raw workload contents.
Use the shared `Results` and schema 1 path. Schema 1 joins item paths with dots and infers resources from named members, so validate the proposed
kind and namespace layout against old reports, comparison, exports and exceptions before committing it to the external contract. The prototype
covers a pair of dotted names and retained evidence through the schema mapping. Historical Kubernetes shapes require the separate external-contract
inventory. Keep report templates offline, with existing escaping, data-only decoding and loopback/origin protections.

#### PCI-10A.13 engine integration evidence

The existing Assessment Engine evaluates all 47 coverage v1.1 rule IDs from projected evidence. Synthetic scenarios verified deterministic
findings, all four outcome counts, local and cross-service collection gaps, and actionable evidence for observed violations. A denied
ServiceAccount or NetworkPolicy list leaves the dependent workload decision unknown while other observed declarations remain usable.

| Contract | Verified behavior and reporting dependency |
|---|---|
| Modern identity | The typed resource reference includes the cluster, kind, namespace and name. The evidence retains the UID, API version and policy revision. A Pod and a controller template with the same dotted name remain separate subjects. A matching path after recreation cannot establish the same instance. |
| List members | Container names identify members within their container category. Reordering leaves typed findings unchanged. Duplicate names make the affected decision unknown. Schema 1 groups insecure observations per object, which can attribute one container's attributes to another. Unknown siblings sharing an item path can collapse into one unknown and an unlisted secure count on readback. |
| Exceptions | An exact modern service, rule and resource path accepts only the matching insecure item in the tested object-level case. Unknowns stay unknown. A raw container name is distinct from the shared exception key format, and sibling containers can share a path. Member-level exceptions require an unambiguous key and count/evidence round-trip before activation. |
| Historical comparison | All 181 records and 169 enabled historical identities have dispositions. Historical IDs and exceptions stay with their source. Two historical host-namespace checks can relate to one modern decision, and historical RBAC aggregates can split across controls. Treat scope or evidence changes as coverage changes until per-item equivalence is verified. |

[PCI-10A.14](issues/14-reporting.md) owns the reporting and exception interoperability gaps. Require distinguishable member paths or keys,
individual observed attributes, and lossless outcome counts through the shared report contract before advertising per-container
reporting or exceptions. The typed Assessment Engine and schema 1 code were reused for this isolated verification. See
[PCI-10A.13 acceptance](issues/13-engine.md) and the [historical disposition](historical-disposition-v1.md#identity-exceptions-and-comparison).

## PCI-10A.14 reporting integration proposal

The [schema 1 candidate](../../tests/pci_10a_schema1_candidate.py) writes optional `evaluation_summary.kspm_items_v2` tables for
explicitly selected modern Kubernetes findings and can read v1 rows. Each v2 item references its subject and evidence and preserves its
setting, member name, outcome and exception state. Subjects carry shared UID, API version and profile values. The reader validates the
tables against existing counts and flagged, excepted and unknown paths. The unmodified typed schema 1 decoder retains the finding shape
and counts through the compatibility fields. Detailed v2 evidence requires the candidate reader.
Candidate readback rejects old KSPM evidence when recorded counts show a loss that cannot be reconstructed. Older
synthetic object-level schema 1 fixtures still use the existing behavior. Historical schema 0 restoration and old-report parity
remain subject to integration tests. Keep original archives immutable.

An opt-in `k2:` exception key uses the rule, stable cluster, resource path, observed UID, optional named member, setting and violation.
Missing-object items use the named target within the cluster. The candidate requires an exact keyed exception for every insecure item.
Non-violation version and profile context does not affect the key. A recreated object has a different UID and does not inherit the
exception. The shared engine still permits path-only entries. Production integration requires opt-in enforcement of keyed exceptions. Historical exception
identifiers have no automatic mapping. The independent [external contracts](../../docs/pci/EXTERNAL-CONTRACTS.md) govern CLI flags,
status codes and paths. The isolated argument handoff requires an approved file and context. A synthetic browser view verifies escaped
evidence after both codecs. Production rendering must independently preserve escaping and offline operation.

The private candidate wheel uses an explicit Python module allowlist, the known SDK pin and preserved license files. It installs
offline and introduces no registered command or plugin. Reconcile packaging with the AWS distribution owners after
[ticket 49](../pci-01r/issues/49-aws-gate.md). The actual AWS-only wheel, source distribution and image need evidence that they exclude
KSPM modules and dependencies. Production activation also requires the compatibility distribution, explicit bridge behavior and shared
AWS, Azure and GCP report checks. Existing readers and commands remain available for rollback. See [PCI-10A.14](issues/14-reporting.md).

## Parallel development and shared ownership

| Classification | Files and owner | Rationale, alternative and compatibility | Required verification |
|---|---|---|---|
| Provider-specific and independently implementable | Proposed Kubernetes provider, rule and test paths above. PCI-10A branch owns these files and branch-local acceptance/provenance. | Tickets 02–12 can specify and test within existing boundaries before 49. Ticket 13 may prepare isolated engine contracts; ticket 14 may prepare isolated integration tests. Dedicated Kubernetes modules keep the work outside AWS artefacts and avoid parallel edits to common code. | Import/shared contract checks, synthetic discovery and pagination, allowed operations, TLS/credential isolation, lifecycle, evidence and four outcomes according to each ticket. |
| Existing shared contracts reused unchanged | `piarun/providers/contract.py`, `piarun/model/`, `piarun/rules/contract.py`, `piarun/engine/`, `piarun/contracts/`, `piarun/report/contract.py`. | No shared schema, provider abstraction or runtime extension is necessary for the isolated lane. A provider-neutral extension is only considered if a later ticket demonstrates a contract gap. | Re-run the KSPM contracts against current `main` and verify shared-contract preservation. |
| Shared change requiring coordination | `piarun/providers/run_context.py` only if a common lifecycle need is demonstrated; `ScoutSuite/bridge/{run,collected,evidence,gaps,findings}.py`, `ScoutSuite/core/{rule_evidence,item_identity,earlier_run}.py`, `ScoutSuite/output/html.py` and adjacent result writers for integration. Shared scanner/contract owners coordinate with AWS. | Prefer an adapter-side lifecycle and existing typed inventory plus the existing bridge. If bridge/report glue is needed, keep it at composition and reuse the engine/serializers. Resolve provider policy selection, path ambiguity, gap presentation and historical mapping there only where integration tests require changes. Preserve schema 1, exceptions, stable IDs, old reports and incomplete status. Production edits wait for 49. | Current-main synthetic engine and evidence tests; AWS/Azure/GCP regression; JSON/SQLite and schema 0 history, exceptions, comparison, export, HTML escaping and offline viewer tests. |
| Deferred integration after AWS Independence Gate | `ScoutSuite/{__main__.py,core/cli_parser.py,providers/__init__.py,providers/base/authentication_strategy_factory.py}` and `ScoutSuite/bridge/` for dispatch. `pyproject.toml`, `MANIFEST.in`, `requirements*.txt`, `constraints/` and distribution verification for packaging. Canonical `docs/pci/ledger/` and shared acceptance records are reconciled during integration. | AWS owns the gate baseline and AWS-only profile. Keep test composition local until 49 passes. Prefer an explicit bridge selection and Kubernetes-capable compatibility distribution with a resolved optional dependency if the distribution design permits it. Preserve flags, exit codes, entry points and rollback. Validate that the AWS-only packaging allowlist excludes Kubernetes modules, rules, SDK and data. Avoid placing Kubernetes on the AWS dependency graph. | Compatibility CLI and rollback smoke, package manifest/lock/licence/advisory and installed-artifact checks, AWS-only artifact exclusion, cross-provider regression and canonical provenance/architecture gates. Production switch requires separate owner approval. |

## Sources and unresolved contracts

Official sources reviewed for this boundary include Kubernetes [API Discovery](https://kubernetes.io/docs/concepts/overview/kubernetes-api/),
[API conventions and pagination](https://kubernetes.io/docs/reference/using-api/api-concepts/), [object names and UIDs](https://kubernetes.io/docs/concepts/overview/working-with-objects/names/),
[kubeconfig trust](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/), and the
[official Python client](https://github.com/kubernetes-client/python). Ticket 02 records dated server/client versions, the pin and license/advisory
review. This slice specifies a boundary without claiming a support matrix. Historical identifiers and exception mappings depend on independent
external-contract evidence. Production registration, packaging and switching depend on ticket 49 and later acceptance. Rollback for this slice
is a local revert of the architecture record and synthetic tests.
