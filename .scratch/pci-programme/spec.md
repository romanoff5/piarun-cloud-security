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
- Ticket 48 retains its AWS-only independent distribution and legacy compatibility contract. After ticket 49 passes, extend the independent distribution to AWS and Azure through the approved Azure integration and package acceptance process. Verify absence of inherited implementation and excluded provider dependencies in each claimed independent artifact. Do not remove existing compatibility routes prematurely.
- Defer PCI-09B GCP modernisation, including rule rewrites and discretionary SDK changes, until the AWS and Azure milestone is accepted and the owner reprioritises it. Preserve existing GCP functionality and completed work. Raise any genuine shared dependency or security blocker for explicit disposition; do not use it to initiate the deferred workstream.
- Complete the existing PCI-10A Kubernetes workstream (ticket 58) alongside AWS and Azure. Preserve accepted implementation and reviews, reconcile actual remaining work, and finish approved coverage, outstanding acceptance checks and integration in dependency order. Ticket 49 and existing owner approvals remain mandatory for production integration and default switch. Do not expand Kubernetes scope or delay the AWS and Azure critical path unnecessarily. Defer Alibaba, Oracle and DigitalOcean modernisation; preserve completed work and existing compatibility. No provider retirement is authorised.
- Use the existing dependency graph and tickets, including 31, 38, 42–48 and 49 where applicable. Reconcile actual status before starting work; do not duplicate concurrent implementation. Prioritise acceptance-blocking defects and the critical path rather than new services, rules or cosmetic enhancements.
- Milestone acceptance requires verified AWS and Azure scan-to-report operation, approved rule and evidence coverage, explicit incomplete-assessment handling, supported installation and rollback, required full and cross-provider CI, artifact-specific provenance and licence checks, and independent acceptance evidence. Live testing, deployment, pushes, merges and default switches remain subject to existing authorisation requirements. Document any unverified operational limits; do not claim live validation or licensing autonomy without evidence.
- The full programme remains the strategic objective. Deferred providers retain their existing compatibility and licensing obligations; this milestone is not a declaration of repository-wide independence or permission to remove attribution.

## Final acceptance
Demonstrate independent implementation of all targeted inherited components, no ongoing ScoutSuite runtime or update dependency, preserved or improved behavioural coverage, documented provenance and third-party licence compliance, and consistent independent product identity. Report any remaining inherited expression, mandatory attribution or licensing constraints explicitly. Technical independence and licensing autonomy are distinct acceptance questions; neither may be declared solely on similarity metrics. The owner chooses the final licence once the evidence supports that choice.

## Public repository safety
No customer data, credentials, real assessment results, confidential infrastructure details or actionable descriptions of unresolved product vulnerabilities in public specifications, evidence or CI artefacts. Preserve all existing repository security and offline testing rules.
