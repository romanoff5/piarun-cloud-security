# 49 — AWS Independence Gate

Status: needs-triage
Phase: AWS gate. Size: M. Blocked by: [48](48-two-distributions.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A decision, with evidence, whether the delivered AWS artefacts contain inherited implementation.

## Scope

- Build wheel, source distribution, image and two reports from one commit in a clean environment.
- A list of every file, also inside archives, each with its ledger entry or third-party notice.
- Comparison with the upstream reference as support; review of every hit and of a sample without hits.
- Licenses, advisories and notices.
- Boundaries of dependencies: declared, resolved and imported packages; no import, entry point, plugin or data file leads from `piarun` to an inherited or other-provider part.

## Parallel Kubernetes work (E-64)

- This gate is independent of [ticket 58](58-kubernetes-evaluation.md): isolated PCI-10A planning, implementation and testing may proceed in parallel, and neither its progress nor its completion is a prerequisite for the AWS gate.
- Assess the AWS-only artefacts from a clean, recorded commit of `main` after ticket 48, without merging the KSPM work branch or adding its code, SDK, dependencies, plugins, entry points or data to the AWS-only distribution.
- A pass remains mandatory before integrating the new KSPM capability into `main` or switching its default adapter. It does not itself approve Kubernetes integration, acceptance, retirement or licensing autonomy.

## Tests

- A planted inherited file, renamed and reformatted, is found in each artefact.
- A synthetic scan runs where `ScoutSuite` is not installed.

## Acceptance

- Pass or fail for each artefact, signed by a reviewer.
- The report says what the gate does not decide: repository, history, prior distributions, licensing autonomy.

## Rollback

Not applicable; the gate changes nothing.


## Single distribution decision (2027-01-01)

The AWS-only gate remains mandatory and unchanged in rigour. No compatibility distribution is required. After independent Azure and Kubernetes integration, repeat artifact inventory, dependency and provenance checks for the combined distribution; do not infer licensing autonomy from the AWS gate.

## Gate execution and acceptance matrix (2027-01-01)

- Preconditions: accepted tickets [46](46-large-reports.md), [47](47-scan-application.md) and [48](48-two-distributions.md), applicable PCI-07/08 gates and recorded clean main commit. Record toolchain, lockfiles, build commands, artifact hashes and reviewer identity. Build wheel, sdist and image from that same commit; inspect nested archives and installed contents, not only the source tree.
- Validate clean installation, supported AWS CLI contracts, synthetic scan, historical report reading, export and comparison. Exercise the ticket 46 large-report fixtures and existing PCI-02 budgets, including browser checks and D-17 regression. Verify canonical completeness and no evidence truncation. Exercise ticket 47 exit codes, stage failures, cancellation and cleanup using offline fixtures; verify upgrade and rollback to the prior validated release.
- Verify AWS-only provider registration, help and entry points; reject unsupported providers before authentication, SDK construction or network access. Inspect declared, resolved, installed and imported dependencies, including direct, transitive and dynamic imports, plugins, assets and data files. No inherited runtime, migration bridge, deferred-provider code or SDK dependencies in the AWS artifacts. Verify in an isolated environment without the upstream package or source checkout.
- Produce per-artifact manifests and SBOMs; map shipped files to provenance ledger entries or legitimate third-party records. Review upstream similarity hits and a documented sample of non-hits; retain renamed/reformatted planted-file positive controls for each artifact, and reference-file exclusion controls. No unexplained matches, missing provenance or uninspected components may be accepted.
- Record dependency vulnerability/advisory, secret and licence scan results using approved tooling and recorded advisory data freshness; preserve mandatory notices. Apply existing security acceptance policies, document any permitted exceptions and obtain required approvals. Missing or inconclusive evidence is not a pass. Preserve existing offline, architecture, performance and security gates; do not weaken thresholds, bypass checks or use live cloud credentials.
- Produce a signed pass/fail matrix per artifact and requirement, with reproducible commands, evidence locations, hashes, reviewer findings and limitations. Any mandatory failure or unverified requirement blocks gate acceptance; remediate and repeat affected checks on the exact candidate commit. No implementation or integration switch is authorised by this gate alone.

## Downstream integration and finalisation

- Azure and Kubernetes may proceed independently in isolated worktrees under existing approvals. Neither is a prerequisite for this AWS-only gate. A pass is required before either integration into main; each provider still requires its own acceptance and applicable owner switch approval. Repeat artifact, dependency, provenance and relevant regression checks after each integration and for the combined distribution.
- Hand off a tracked migration-only retirement inventory (paths, dependencies, owners and acceptance evidence) to PCI-11. Repository-only inherited material may remain pending approved retirement but must not enter the independent artifacts.
- Hand off manifests, SBOMs, provenance records, positive-control results and signed acceptance evidence to PCI-12 for combined-distribution independence and Zero Upstream References verification. This gate does not establish repository/history cleanliness or licensing autonomy, authorise removal of mandatory notices, or approve history rewrite or destructive operations.
