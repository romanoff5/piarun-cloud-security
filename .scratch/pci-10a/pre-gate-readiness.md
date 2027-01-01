# PCI-10A readiness before the AWS Independence Gate

Status: independent preparation. This record supplements [PCI-10A.14](issues/14-reporting.md), [PCI-10A.15](issues/15-review.md)
and [PCI-10A.16](issues/16-switch.md) under the [programme charter](../pci-programme/spec.md). Formal acceptance remains open.

See the later [PCI-10A.20–30 acceptance record](remediation-acceptance.md) for updated isolated regression and report measurements, and the
[follow-up review](followup-review.md) of 2027-01-01 for the reconciliation with `main`, the SDK pin and what still blocks the integration. Where this page
asks for an upstream projector, the [filter inside the scanner](issues/32-scanner-filter.md) has replaced it by decision of the owner.

## Independent review and disposition

An independent read-only OpenAI Codex reviewer session, `kspm_reviewer`, examined `ticket-58@d3b43ccac` on 2026-12-30. Its scope was
56 independently authored provider and rule files, 35 KSPM test files for coverage metadata, 21 provenance records and the accepted
matrices, workload and cluster boundaries, RBAC manifest and dispositions. It ran 313 guarded focused tests successfully. It confirmed
47 rule IDs in seven domains, 24 grant rows covering 21 scoped list resources and ten exact non-resource GET paths, and found no direct
or dynamic imports from the inherited or AWS adapter in the reviewed files. The read-only review used no inherited
Kubernetes rule text, implementation, templates, fixtures, account data or credentials. Comparison with inherited expression and the
canonical inherited-lines baseline require a separately scoped checker when the reconciled files and artifacts are available.

| Area | Finding and follow-up |
|---|---|
| Discovery completeness | An omitted aggregate resource list could be treated as verified empty. The stable group now uses the already allowed exact v1 fallback. A missing version member is malformed. Verified empty lists remain distinct. |
| ServiceAccount token projections | An admitted Pod can contain automatically added token projections that resemble explicit declarations. `KSPM-ID-06` uses verified origin where available and reports unknown when live origin is unresolved. Controller templates retain explicit declaration semantics. Volume names supply no proof, and no token value is read. [ServiceAccount admission](https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/). |
| Credential and data boundaries | The native SDK connector allows only version and discovery. Ordinary resource lists can contain literal env values and annotations, so even an RBAC-authorized raw list is blocked before credentials reach the connector. Projected list paths remain governed by the unchanged 24 grants. A projected reader must match both the account identifier and approved HTTPS origin. Redundant ClusterRole metadata labels are rejected. |
| Completeness, identities and exceptions | Guarded fixtures distinguish denial and incomplete scope, preserve each observed violation and associate evidence with cluster, namespace, kind, object and UID. The prepared modern member-exception path requires a scoped key and keeps the original member name in reports. Path-only member entries stay ineffective. Historical exception strings stay in their original archive. |
| Performance and resource use | The offline paginated benchmark exercises 47 rules over 1,500 and 6,000 Pods and 20 and 80 same-namespace policies. It checks full enumeration, namespace selection and completed inventory. NetworkPolicy selection and admission binding joins still revisit candidate objects. The structured report candidate uses more space than the existing schema 1 view. The production integration must measure and preserve actionable evidence within a validated report budget. |
| SDK and licensing | The installed Python 3.14.4 SDK closure contains 27 distributions matching the reviewed version rows. An OSV batch query on 2026-12-30 returned no matching advisories for the exact closure. The SDK license is Apache-2.0. Preserve notice obligations and obtain a distribution decision for the GPL-2.0-only project and SDK before shipment. Repeat the resolved lock and advisory review on final artifacts. [Compatibility and license evidence](compatibility-v1.md#dependency-licensing-and-advisories), [OSV API](https://google.github.io/osv.dev/api/), [Apache compatibility guidance](https://www.apache.org/licenses/GPL-compatibility.html). |

The provider, report and installed-wheel tests use synthetic evidence. The declaration checks establish neither runtime authorization nor
enforcement, and the isolated wheel supplies no AWS-only artifact evidence. `KSPM-ID-06` origin classification and filtered Pod and
Namespace label projections depend on explicitly authorized upstream evidence. Binding an asserted origin checks configuration, while
the production composition must verify the projector's identity, routing and proof that it applies policy before transfer. A trusted
projection must include only required label keys and distinguish omitted evidence from verified absence. No native full-list fallback
or raw workload collection is eligible to fill this gap.

## Synthetic resource and report measurements

Windows Python 3.14.4 with SDK 37.0.3. Single-run measurements, with all 47 rules and guarded pagination. The encode time measures
in-memory JSON serialization. `--memory` is a separate `tracemalloc` run for Python allocations and does not measure process RSS.

| Pods / policies | Selection and report view | Collect | Assess | Encode | Payload | Peak Python allocations |
|---|---|---:|---:|---:|---:|---:|
| 1,500 / 20 | Selective, schema 1 | 0.73 s | 2.36 s | 0.36 s | 5.51 MiB | 59.91 MiB |
| 6,000 / 80 | Selective, schema 1 | 1.04 s | 14.95 s | 0.72 s | 22.07 MiB | 190.23 MiB |
| 1,500 / 20 | Dense, item evidence candidate | 0.49 s | 2.42 s | 1.47 s | 26.11 MiB | Unmeasured |
| 6,000 / 80 | Selective, item evidence candidate | 0.81 s | 17.64 s | 3.63 s | 82.36 MiB | Unmeasured |

Run `.scratch/pci-10a/measure-projected-assessment.py --pods 6000 --policies 80` with the isolated interpreter. `--candidate` writes
the proposed member rows, `--dense` makes every policy select every Pod, and `--memory` separately measures traced allocations. The
candidate's 82.36 MiB exceeds the 45 MB reference for the [existing AWS report fixture](../../docs/pci/PCI-02/BUDGETS.md). Preserve every
item and measure disk formats, parsing and actual viewer behaviors with the composition chosen after Ticket 49. Large dense selection
and high-cardinality admission binding scenarios remain outside the measured envelope.

## Remaining work by dependency

| Dependency | Work and exit evidence |
|---|---|
| Independently executable and exercised | Validate the reporting and CLI candidates, archive envelope reading, member identity, projection guards, fixed rules, synthetic platform cases, and artifact installation. Keep results and measurements at the isolated commit. |
| Prepared and awaiting integration | Promote the candidate through explicit provider dispatch. Reuse shared codecs, exception handling and existing renderers, including legacy supported paths. Run historical end-to-end restoration and existing provider comparisons on reconciled code. |
| Technical prerequisite | Supply and review an authorized projector with cluster binding, data minimization, scope and completeness evidence. The `origin/main` compatibility constraints at `7b297915f` pin SDK 36.0.3. Reconcile them with the isolated 37.0.3 target and decide licensing and notices. Supply sanctioned sanitized historical samples or verified independent equivalents for end-to-end compatibility. Verify the actual member report size and viewer limits. |
| Ticket 49 gate | Record the AWS-only gate pass on current clean `main`, including exclusion of KSPM code and SDK. Reconcile canonical provenance, ratchets, cross-provider regression and installed artifacts. Close formal PCI-10A.14 and PCI-10A.15 only after the reconciled evidence passes. |
| Separate owner approval | Decide historical identity and exception migrations, approve live or managed test scopes where relevant, approve the default switch and make a separate retirement decision after rollback and preservation evidence. |

## Integration checklist after Ticket 49

1. Record the passed [AWS Independence Gate](../pci-01r/issues/49-aws-gate.md), its checked SHA and signed artifact evidence. Keep that
   verified AWS-only profile and the legacy scanner build available. Reconcile the isolated branch from the resulting `origin/main`
   in its own worktree. Record both SHAs and repeat scoped tests where contracts changed.
2. Coordinate shared CLI, dispatch, reporting and packaging changes with their owners. Wire the approved projector and exact TLS origin,
   prove positive redacted evidence and denial of arbitrary fields, alternate origins, metadata fallbacks and raw lists. Verify scoped RBAC,
   provider/executor permissions and label coverage. Use only separately authorized disposable clusters for any live verification.
3. Keep the legacy report bytes, local assets, historical report version, IDs, original paths and exception companion immutable. Test
   schema 0 and 1 JavaScript/JSON and SQLite archives plus the real historical reader, browser, comparison and exports. Distinguish
   equivalent decisions, obsolete reports, missing coverage and recreated objects. Keep modern report writes at a separate path.
4. Require review of each [historical disposition](historical-disposition-v1.md) before translating any exception. Preserve exact
   service, rule, resource, scoped member and UID evidence. Quarantine positional, conflicting, stale and unproven entries. Keep a
   reversible record with input bytes, mapping version, reviewer, approved decision, skipped entries and exact target identities.
5. Build and install the AWS-only and compatibility wheel and source packages and required images from the same reconciled SHA. Check
   declared, resolved, imported and archived components, license notices, installed entry points and rollback. Verify absence of KSPM code
   and SDK in AWS-only artifacts. Test the authorized SDK/Python matrix and target offline installation with the final lock.
6. Run the existing full CI and shared AWS, Azure and GCP offline gates, plus the 47-rule KSPM suite, import and architecture ratchets,
   inherited-lines audit, provenance review, dependency advisories, malicious report/escaping cases, performance and installed-artifact
   tests. Publish the exact commands, SHA, results, limitations and independent checker records under formal PCI-10A.14 and PCI-10A.15.
7. Record the owner's separate switch decision and the selected version. Rehearse on isolated installations. Compare legacy and new run
   inventories and reports side by side, including errors, exception behavior and offline report opening. Retain the previous install and
   branch checkpoint. On rollback, restore the former adapter and scanner selection, keep new reports as separate archives and restore
   exception companions from original bytes. Verify the restored CLI and report reader before closing the switch ticket.
8. Retain the legacy adapter and historical report route until the documented retirement gate, rollback window and separate owner
   approval. Preserve applicable license and attribution throughout.

Estimated remaining effort after a successful Ticket 49 gate is **5–8 engineer-days** once the production projector, license decision
and sanctioned compatibility fixtures are available. This covers reconciliation, shared integration, artifact and cross-provider
regression, formal review and the controlled switch rehearsal. Projector delivery, live verification approvals and review wait time
depend on the deployment design and are outside that estimate.
