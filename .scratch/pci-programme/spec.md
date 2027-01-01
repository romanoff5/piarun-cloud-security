# PCI Programme Charter — Full Implementation Independence & Licensing Autonomy

Date: 2026-12-25
Status: Owner-approved strategic direction
Scope: All Piarun Core Independence (PCI) phases

## Purpose
Develop Piarun Cloud Security as an independently maintained product with its own implementation, architecture, identity and licensing autonomy. The objective is complete independence from inherited ScoutSuite implementation, not merely reduced coupling or cosmetic rebranding. No ongoing upstream synchronization or dependency on ScoutSuite releases is planned. Retaining GPL voluntarily remains a valid owner decision; changing the licence is not a mandatory programme outcome.

## Engineering principles
- Identify and progressively replace remaining upstream-derived implementation, including core, provider adapters, resource models, orchestration, rules, findings descriptions, tests, fixtures, templates, reporting and supporting assets.
- Retain independently developed components where provenance and quality support retention; avoid unnecessary rewrites.
- Derive new implementations from product requirements, official provider documentation, standards, independently specified behavioural contracts and synthetic test cases. Functional equivalence and interoperability are acceptable.
- Do not treat renaming, translation, formatting, mechanical refactoring, changed-line percentages or AI-generated rewrites as proof of independence.
- Preserve or improve assessment correctness, actionable evidence, compatibility, security, performance and regression coverage. Follow AGENTS.md, offline validation and existing provider scope constraints.
- Maintain evidence of design decisions, component provenance, sources, dependencies, tests and replacement acceptance. Independently authored tests may reproduce functional expectations; copied test implementations and expressive fixtures remain subject to applicable rights.
- Use incremental, reversible changes with explicit acceptance and retirement criteria. No unnecessary infrastructure or big-bang rewrite.

## European software copyright framework
Use EU software copyright principles, including Directive 2009/24/EC, particularly Articles 1(2), 4, 5(3) and 6, and the Court of Justice judgment SAS Institute Inc. v World Programming Ltd, C-406/10, 2 May 2012, as the legal design context.

Primary references:
- https://eur-lex.europa.eu/eli/dir/2009/24/oj
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62010CJ0406

Distinguish unprotected functionality, ideas and principles from protected expression. Independent implementation of equivalent functionality is permissible in principle; this is not blanket permission to copy source code, expressive documentation, assets or other protected material. Observation, study and testing rights and interoperability-related exceptions have statutory conditions. The SAS case involved developers without access to the original source code; it does not automatically establish independence for a rewritten derivative. Prior source exposure does not by itself prohibit independent development, but provenance evidence matters. Clean-room separation is an evidentiary option, not a universal prerequisite. Consider applicable Polish implementation of EU law and other relevant rights and jurisdictions where distribution requires it.

## Licensing and product identity
Preserve applicable GPL terms, copyright and modification notices, and third-party attribution throughout transitional releases. Historical versions retain their applicable licences. Do not remove mandatory notices, relicense, rewrite Git history or assert legal independence solely because of extensive changes, lack of upstream maintenance or absence of identical lines.

Use Piarun Cloud Security consistently as the product identity. Remove obsolete or optional upstream branding where lawful and technically appropriate. Distinguish historical provenance records and legally required notices from customer-facing branding. The final independent product should have no unnecessary ScoutSuite association or runtime dependency.

At the final gate, assess remaining protected upstream expression, contribution rights, third-party dependencies and assets, unresolved provenance and distribution obligations. Document whether independent licensing is supportable; unresolved rights must remain explicit. Any licence change or removal of legally required attribution is a separate owner decision based on sufficient evidence and appropriate legal review where uncertainty warrants it. This charter is an engineering policy, not a legal opinion.

## Programme governance
All subsequent PCI specifications, tickets, architecture decisions and acceptance reports must reference this charter and translate its principles into concrete phase-specific requirements. Follow repository tracker conventions under .scratch/. PCI-01 remains the analytical baseline; incorporate this direction into its roadmap without restarting completed work or expanding into production rewrites. Reconcile recommendations with actual audit evidence. Do not automatically start subsequent phases before owner review of the roadmap.

## Stabilisation and delivery discipline

Owner direction, 2026-12-31. Apply at the next safe checkpoint without interrupting in-flight work.

- Freeze discretionary feature expansion in AWS and Azure until their existing acceptance criteria are met. Continue approved independence work and required security coverage; new optional features belong in the backlog.
- Triage each defect by demonstrated impact, affected scope and origin (inherited defect, replacement regression or newly identified requirement). Reuse existing tickets and evidence. Block integration on changed-feature correctness/security failures, false secure results, material evidence loss, secret exposure, wrong-account selection, unsafe report persistence or other mandatory gate failures. Do not defer these merely because a severity label is low.
- Fix other defects within the current scope when necessary for acceptance; propose deferral of non-blocking inherited defects, cosmetic issues and optional enhancements with rationale, residual risk, owner decision where required, tracking ticket and review condition. Never silently close or waive a defect.
- Prefer one primary implementation session, sequential dependency-ordered slices and context reuse. Use only the minimum separate sessions required for approved clean-room role separation and independent review. Consolidate reviews at coherent checkpoints where existing requirements permit; re-review repairs and affected contracts, widening scope when evidence indicates systemic risk. Do not repeat completed research or repository-wide audits without a concrete reason.
- Follow AGENTS.md: run only targeted local tests and quick gates, never the full local suite even in shards. Required full and cross-provider CI remains mandatory at the prescribed acceptance checkpoints; push and CI execution require existing authorisation. No gate, assertion, coverage requirement or provenance control may be weakened to save tokens or time.
- Carry lessons from AWS and Azure into subsequent provider specifications, especially GCP: representative documented SDK response shapes, partial pagination and denied reads, authentication failures, scope attribution, missing evidence, replay across catalogue versions, JSON/SQLite round trips, atomic report and exception persistence, hostile metadata and secret filtering. Use supported SDKs and resolve obsolete dependency interfaces (including pkg_resources) rather than institutionalising temporary test-environment downgrades.
- At each milestone report newly found, fixed, reopened and remaining defects by origin and priority, outstanding acceptance gates, and implementation versus formal acceptance status. Use existing progress records rather than a new reporting system. Do not equate cumulative defect counts, changed lines or subjective percentages with completion.
- Once mandatory acceptance criteria pass and remaining non-blocking risks have an explicit disposition, close the stage and proceed in dependency order. Ticket 49 remains the prerequisite for production integration and formal acceptance of isolated replacement providers; this amendment does not authorise a switch, push of implementation branches, deployment or live testing.

## Priority milestone — AWS & Azure Production Readiness

Owner direction, 2027-01-01. This delivery priority supersedes the default progression into additional provider modernisation, but does not waive any existing acceptance gate or authorise an otherwise restricted action.

- Prioritise a production-ready independent AWS and Azure scanner over completing the entire multi-provider independence programme. Complete outstanding AWS work, shared reporting (PCI-07), scan orchestration and CLI (PCI-08), ticket 48 and ticket 49, then complete Azure artifact acceptance and integration in dependency order.
- Preserve completed isolated Azure implementation and accepted source/behaviour reviews. Finish outstanding approved Azure requirements, including usable policy configuration where required, documented collector gaps, package boundaries, installed artifact verification, compatibility, upgrade and rollback. Reopen accepted reviews only for concrete regression evidence or mandatory outstanding acceptance checks.
- Ticket 48 delivers one independent distribution, initially AWS-only. No compatibility distribution is required. After ticket 49 passes, integrate Azure and Kubernetes independently with their own acceptance gates and repeat artifact provenance checks for the combined product.
- Defer PCI-09B GCP modernisation, including rule rewrites and discretionary SDK changes, until the AWS and Azure milestone is accepted and the owner reprioritises it. Preserve completed independent work and requirements, not legacy runtime availability. Raise any genuine shared dependency or security blocker for explicit disposition; do not use it to initiate the deferred workstream.
- Complete the existing PCI-10A Kubernetes workstream (ticket 58) alongside AWS and Azure. Preserve accepted implementation and reviews, reconcile actual remaining work, and finish approved coverage, outstanding acceptance checks and integration in dependency order. Ticket 49 and existing owner approvals remain mandatory for production integration and default switch. Do not expand Kubernetes scope or delay the AWS and Azure critical path unnecessarily. Defer Alibaba, Oracle and DigitalOcean modernisation; preserve completed independent work and requirements. The owner authorises retirement of inherited provider runtime support.
- Use the existing dependency graph and tickets, including 31, 38, 42–48 and 49 where applicable. Reconcile actual status before starting work; do not duplicate concurrent implementation. Prioritise acceptance-blocking defects and the critical path rather than new services, rules or cosmetic enhancements.
- Milestone acceptance requires verified AWS and Azure scan-to-report operation, approved rule and evidence coverage, explicit incomplete-assessment handling, supported installation and rollback, required full and cross-provider CI, artifact-specific provenance and licence checks, and independent acceptance evidence. Live testing, deployment, pushes, merges and default switches remain subject to existing authorisation requirements. Document any unverified operational limits; do not claim live validation or licensing autonomy without evidence.
- The full programme remains the strategic objective. Deferred providers are planned, unsupported platforms; existing licensing obligations remain; this milestone is not a declaration of repository-wide independence or permission to remove attribution.

## Final acceptance
Demonstrate independent implementation of all targeted inherited components, no ongoing ScoutSuite runtime or update dependency, preserved or improved behavioural coverage, documented provenance and third-party licence compliance, and consistent independent product identity. Report any remaining inherited expression, mandatory attribution or licensing constraints explicitly. Technical independence and licensing autonomy are distinct acceptance questions; neither may be declared solely on similarity metrics. The owner chooses the final licence once the evidence supports that choice.

## Public repository safety
No customer data, credentials, real assessment results, confidential infrastructure details or actionable descriptions of unresolved product vulnerabilities in public specifications, evidence or CI artefacts. Preserve all existing repository security and offline testing rules.


## Owner decision — Single Independent Distribution (2027-01-01)

The owner supersedes the former two-distribution and legacy-provider availability requirements. AWS, Azure and Kubernetes are the target supported platforms; GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are planned, not supported in the target distribution. Preserve current working code until the relevant replacement and retirement gates pass. Do not remove historical report data compatibility, mandatory notices, provenance records or existing acceptance gates. Keep any optional upstream reference checkout outside the tracked source tree or under ignored `/.reference/scoutsuite/`; never package, import or commit it. Existing tracked inherited files require explicit removal after dependency and test migration; ignore rules alone do not untrack them. No history rewrite. See tickets 47–49 and the programme charter.


## Owner decision — PCI-11 and PCI-12 finalisation (2027-01-01)

### PCI-11 — Legacy retirement and repository cleanup

After the applicable AWS, Azure and Kubernetes acceptance gates, inventory and remove tracked inherited runtime, unused provider adapters, obsolete assets, bridges, dependencies and optional upstream branding. Retain historical report data compatibility, required notices and provenance evidence. Optional upstream reference checkouts must remain outside Git and all distribution artifacts. Verify clean installation, rollback, artifact inventories, regression gates and absence of inherited runtime imports. Do not rewrite Git history in PCI-11.

### PCI-12 — Repository identity, provenance and history finalisation

After PCI-11 and combined distribution independence verification, prepare a separately reviewable clean-baseline proposal. Preserve a secure archival copy of the existing history, provenance ledger, contribution and licence records, acceptance evidence and commit mappings. Assess mandatory notices and licensing autonomy separately; do not remove legally required attribution. Inventory active branches, worktrees, tags, issues, links and rollback requirements. Validate the proposed clean tree in a disposable repository, including artifact equivalence and all mandatory gates. Obtain explicit owner approval of the exact archive, migration and publication plan before any history rewrite, force push, repository replacement or deletion. Preserve the product identity and repository name where feasible. A clean history is optional and is not evidence of independent authorship. No destructive operation is authorised by this planning decision.


### Mandatory PCI-12 acceptance gate — Zero Upstream References (owner decision, 2027-01-01)

The final product must use exclusively independently authored implementation and approved third-party components, with Piarun Cloud Security as its sole product identity. The target is zero non-mandatory Scout Suite references in the active repository, public product documentation, UI, CLI, package/module names, imports, entry points, paths, assets, metadata, dependency declarations and distributed artifacts. No inherited runtime, compatibility distribution or upstream update dependency is permitted. Preserve historical report data compatibility through independently authored readers; do not silently discard or rename historical evidence.

Before acceptance, inventory and scan the tracked clean-baseline tree, rendered UI/help/docs, wheel, sdist, container filesystem and metadata, dependency graph and representative newly generated reports. Check case-insensitive spelling variants, old package and command names, upstream URLs, branding assets and encoded/archive contents. Verify clean installation and synthetic assessments for AWS, Azure and Kubernetes without inherited modules. Use positive controls to demonstrate detection; review every match, including false positives. Do not treat string absence as proof of independent authorship. Require provenance review and existing security, regression, packaging and provider acceptance gates. Preserve mandatory notices and third-party rights; any unavoidable reference requires a documented legal basis and explicit owner disposition, not a blanket allowlist. Do not claim absolute zero if exceptions remain.

Keep historical provenance, prior source/history and legally necessary evidence in a separate secure archive, not the active product or distributed artifacts unless legally required. The proposed public clean Git baseline must contain no optional upstream references, including commit messages and reachable history. Preserve archive integrity and rollback mapping. Publication, history replacement and any licence or attribution change require separate explicit owner approval after verification. No history rewrite or removal of legally required notices is authorised now. Record gate evidence in the archival acceptance record so the final public baseline need not contain the upstream name merely to describe this gate.

### PCI-12 — Explicit legacy screenshot history purge (owner decision, 2027-01-01)

The Zero Upstream References gate also covers binary visual material, not only searchable text. Explicitly inventory and exclude the obsolete side-by-side Scout Suite/Piarun screenshots formerly tracked at `docs/design/screenshots/dashboard.webp`, `docs/design/screenshots/finding-details.webp`, `docs/design/screenshots/findings-390.webp` and `docs/design/screenshots/resource.webp`. Record their historical blob IDs and inspect renamed, copied or re-encoded variants. The proposed public baseline must contain none of these comparison images in its tree or reachable commit/tag history. Verify all refs in scope and document any residual hosting-side PR refs, caches or objects requiring GitHub Support; do not claim server-side erasure without confirmation. Preserve Piarun-only screenshots, approved visual regression fixtures, mandatory notices and secure archival provenance. Apply the existing PCI-12 archive, disposable-repository validation, active-workstream reconciliation and separate owner publication approval requirements. This criterion does not authorise a history rewrite now.


## Owner decision — source integration versus activation (2027-01-02)

This decision supersedes earlier wording that prohibits merging independent Azure or Kubernetes source into main before ticket 49. It does not waive any quality, security, provenance, dependency or licence gate.

- Source integration: reconcile existing ticket-50 and ticket-58 work with current origin/main, preserving completed work and review evidence. Integrate separately in reversible commits only after applicable targeted and full offline/cross-provider gates, shared-contract review, provenance and licence compatibility checks pass. Resolve actual conflicts and reconcile central records; do not restart completed work. No force push, live testing or deployment.
- Before each merge, prove that inactive provider source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only wheel, sdist and image. Use explicit package boundaries and negative tests; unsupported provider requests must fail before authentication, SDK construction or network access. No default change, advertised support or production activation. If isolation or licensing cannot be demonstrated, keep that provider on its branch.
- Ticket 49 remains mandatory for AWS-only artifact acceptance and before either new provider is activated or included in the supported distribution. It may run on a clean main commit containing inactive source, provided the same strict artifact exclusion, independent installation and provenance evidence is demonstrated. Tickets 46–48 remain prerequisites. Source integration is not provider acceptance; preserve provider-specific acceptance and separate owner switch approval. Repeat artifact, dependency, SBOM, provenance and regression checks after each activation and for the combined distribution.
- PCI-11 retirement and PCI-12 combined independence, Zero Upstream References, mandatory notices, archival evidence and separately approved history publication requirements remain unchanged. Do not remove required attribution or rewrite history. Record source integration and activation as distinct statuses with exact SHAs and evidence. Delete redundant branches/worktrees only after verified integration and preservation of evidence; never discard unmerged work.
- This owner decision authorises preparation and source integration of the existing two workstreams under these conditions, not an unconditional merge or activation. Reconcile branch-local PCI-09A and PCI-10A plans and child tickets with this decision before implementation integration.
