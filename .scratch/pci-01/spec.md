# PCI-01 — ScoutSuite Code Provenance, Dependency & Architecture Audit

Programme: Piarun Core Independence (PCI)
Product: Piarun Cloud Security
Repository: romanoff5/piarun-cloud-security

Charter: [PCI programme charter](../pci-programme/spec.md), added on 2026-12-25. It is authoritative where this spec differs. In particular, all
upstream-derived implementation is to be replaced over the programme, so "do not target zero upstream references" and "never replace solely
because of upstream origin" below describe only the limits of PCI-01 itself.

## Objective and boundaries
Establish evidence-based engineering independence, maintainability, correctness and extensibility. Commercial use does not require abandoning GPL. Do not target zero upstream references or an arbitrary replacement percentage. Retain sound components. This phase is analytical: no production rewrite, new scanning capabilities, rule changes, UI redesign, PDF/DOCX generation, deployment or relicensing. Follow AGENTS.md, tracker, domain glossary and existing modernization roadmap; those repository safety constraints govern execution. Preserve concurrent UX work. Documentation and narrowly scoped offline characterisation tests only where permitted by repository rules.

## Baseline
Record audited commit/tree SHA, branch, remote, working tree, concurrent changes, existing architecture, modernization status and CI requirements. Reconcile material baseline drift. Establish the closest defensible historical upstream ScoutSuite reference from ancestry, tags, manifests and history; distinguish original baseline from later upstream releases. Keep upstream read-only and separate; no merge or runtime dependency. Document uncertainty caused by migration. Never rewrite history or force-push.

## Provenance inventory
Inventory tracked production source, providers, resource models, assessment orchestration, rules, findings, compliance, configuration, CLI, HTML templates/assets, tests, fixtures, packaging, CI, containers, documentation and vendored components. Classify files and mixed-origin functions/classes where practical:
- P1 original upstream; P2 modified upstream; P3 substantially redesigned upstream; P4 locally developed; P5 third-party; P6 generated; P7 uncertain.
Use ancestry, rename detection, blame with limitations, exact and normalized comparisons, structural/AST correspondence and dependency evidence. Account for formatting, renames, moved or split code and common externally prescribed patterns. Similarity and changed-line counts are not proof of copyright ownership or independence. Record high/medium/low/unknown confidence, evidence and unresolved questions. Report file, logical component and source-line counts by category, separately for production and tests; exclude generated/vendor inflation and document denominators and reproducible methodology. Identify legacy concentration in critical paths.

## Architecture and coupling
Reconstruct actual entry points, packages, runtime boundaries, configuration, lifecycle, persistence, logging, errors, packaging and data flows. Trace representative paths using synthetic fixtures only. Preserve existing authentication/provider/facade/resources/preprocessing/rules/postprocessing/report boundaries unless a later approved migration justifies changes. Identify import cycles, global state, implicit contracts, dynamic loading, provider assumptions, collection/assessment/report coupling and difficult-to-test paths. Distinguish source inheritance, runtime/build/test/data-format dependencies, historical names and mandatory attribution. For significant dependencies document consumers, necessity, isolation opportunities, replacement consequences and required tests.

## Component assessment
Evaluate functional value, provenance, architectural quality, maintainability, extensibility, reliability, testability, coverage, dependency complexity, performance, data integrity, replacement effort, migration risk and maintenance cost. Assign RETAIN, REFACTOR, ISOLATE, REPLACE, REMOVE, DEFER or INVESTIGATE with evidence and concrete benefits. Never replace solely because of upstream origin. Assess actual supported, partial, experimental and historical provider integrations; preserve AWS/Azure/GCP compatibility and other registered provider imports. Review SDK boundaries, resource models, error/completeness handling and test isolation. Azure/GCP modernization remains deferred under existing rules; recommendations are not implementation authorization.

## Data integrity and reporting
Document stable resource, finding, rule and exception IDs, severity, evidence, recommendations, compliance mappings, aggregation, deduplication, error/incomplete states and serialization. Preserve actionable identifiers and diagnostic metadata in confidential local reports while keeping public fixtures synthetic. Identify risks of missing/duplicate findings, lost evidence, incorrect severity, account/region association, false success and historical comparison breakage. Define canonical comparison and compatibility strategy. Review HTML reporting separation, JSON/SQLite contracts, offline operation, secure escaping and asset provenance. Coordinate with design unification; no dependency on Security Report application and no PDF/DOCX work.

## Regression and performance readiness
Review existing unit, integration, end-to-end, provider, contract, rule, browser, report, performance and CI gates. Identify missing behavioural coverage. Propose deterministic synthetic fixtures, mocked authentication and APIs, canonical comparisons, golden masters with independent expected outcomes, schema validation, evidence preservation, error-path tests, offline HTML and backward compatibility. Establish guarded offline baseline only as permitted by AGENTS.md and OFFLINE_VALIDATION.md; never assume bare pytest or --local is safe. Deny external network and credential discovery; no live/customer cloud access, default scanner runs or export tools. Record exact checks, versions, failures, skips and limitations; do not weaken gates. Where practical measure startup, synthetic processing, evaluation, aggregation, report generation, memory and report size using controlled workloads; distinguish measured from suspected issues. No optimisation in this phase.

## Licence and IP
Verify original and current licence evidence, exact SPDX designation (GPL-2.0-only versus or-later where supported), file notices, modification notices, contributions, third-party libraries, assets, templates, rules, documentation, fixtures and distribution components. Inventory copyright holders, attribution, compatibility, missing information and ownership uncertainty. Distinguish internal commercial assessments, managed services, hosted SaaS and distributed software. Preserve all applicable notices and terms. No claim of legal independence, no licence changes. Independently designed future components may use official documentation, standards, product requirements and synthetic behavioural tests; ordinary AI-assisted refactoring is not clean-room development. Any future clean-room proposal requires documented role separation, information boundaries and provenance records; relicensing requires separate owner approval and legal review. Technical inventory is not legal advice.

## Target architecture and migration
Produce current and target diagrams and pragmatic modular boundaries for application services, orchestration, provider adapters, resource contracts, assessment, findings, compliance, reporting, configuration and observability as justified. Avoid unnecessary microservices, databases, frameworks or infrastructure. Document alternatives and trade-offs. For each justified replacement specify responsibilities, provenance, benefits, boundary, prerequisites, contracts, compatibility, tests, migration order, rollback, complexity, residual risk and licence considerations. Prefer reversible adapters and additive contracts; temporary compatibility layers require retirement criteria. No big-bang rewrite.

## Prioritisation
Score 1–5 with evidence: architecture/maintainability 25%, reliability/correctness 20%, testability/readiness 15%, legacy coupling 15%, extensibility 10%, maintenance cost 10%, provenance clarity 5%. Report effort and migration risk separately; flag uncertainty rather than invent precision. Dependency ordering overrides numerical rank when justified.

## Proposed subsequent phases (illustrative)
PCI-02 regression safety net; PCI-03 core architecture/data contracts; PCI-04 assessment/findings; PCI-05 provider architecture; PCI-06 rules/compliance; PCI-07 HTML reporting; PCI-08 orchestration/lifecycle; PCI-09 legacy retirement; PCI-10 combined acceptance/provenance reassessment. Reorder, merge, split or omit based on evidence. Each phase needs objective, scope, exclusions, prerequisites, changes, tests, acceptance, migration risks, relative effort and benefits. Do not start subsequent phases automatically.

## Deliverables
Use repository conventions; suggested docs/pci/PCI-01/:
- PCI-01-EXECUTIVE-SUMMARY.md
- PCI-01-PROVENANCE-INVENTORY.csv (path/component, layer, category, upstream correspondence, LOC, confidence, evidence, licence, disposition, notes)
- PCI-01-PROVENANCE-ANALYSIS.md
- PCI-01-CURRENT-ARCHITECTURE.md
- PCI-01-COMPONENT-ASSESSMENT.md
- PCI-01-DEPENDENCY-MAP.md
- PCI-01-REGRESSION-READINESS.md
- PCI-01-LICENCE-ASSESSMENT.md
- PCI-01-TARGET-ARCHITECTURE.md
- PCI-01-ROADMAP.md
- PCI-01-RISK-REGISTER.md (ID, component, impact, likelihood, mitigation, prerequisites, residual risk)
- PCI-01-ACCEPTANCE-REPORT.md
Cross-reference evidence; avoid redundant documentation. Record progress in MODERNIZATION_PROGRESS.md per repository rules.

## Public repository safety
No credentials, customer names/identifiers, real assessment results, internal infrastructure, proprietary materials, raw environment dumps or unlicensed assets in commits, logs or CI artefacts. Describe unresolved vulnerabilities only in general terms publicly; communicate details privately to owner. Respect excluded paths. Use existing tooling; free standard GitHub runners only where justified and consistent with repository rules. No production deployment or stable installation replacement.

## Acceptance and handoff
PASS only with precise baseline, defensible upstream reference or documented uncertainty, material component inventory, evidence-backed classifications, reproducible metrics, architecture/data flows, dependency map, justified dispositions, behavioural contracts, regression assessment, licence inventory, target architecture, dependency-aware roadmap, preserved behaviour and concurrent work, unchanged mandatory gates and public confidentiality. Record PASS/FAIL/BLOCKED/NOT APPLICABLE per criterion with evidence; unresolved mandatory criteria prevent PASS. Final report includes baseline SHA, upstream reference, provenance distribution, significant inherited and local components, retain/replace decisions, dependencies, regression risks, licence conclusions, target architecture, phase sequence, next phase, executed checks, changed files, blockers and final status. Explicitly answer how much inherited implementation remains, what constrains development, what should not be rewritten, replacement benefits, prerequisites, safest next phase and unresolved licence questions. Execute autonomously within repository rules; stop for genuine blockers or irreversible decisions. Do not proceed to PCI-02.
