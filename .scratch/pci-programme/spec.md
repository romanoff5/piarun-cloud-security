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

## Final acceptance
Demonstrate independent implementation of all targeted inherited components, no ongoing ScoutSuite runtime or update dependency, preserved or improved behavioural coverage, documented provenance and third-party licence compliance, and consistent independent product identity. Report any remaining inherited expression, mandatory attribution or licensing constraints explicitly. Technical independence and licensing autonomy are distinct acceptance questions; neither may be declared solely on similarity metrics. The owner chooses the final licence once the evidence supports that choice.

## Public repository safety
No customer data, credentials, real assessment results, confidential infrastructure details or actionable descriptions of unresolved product vulnerabilities in public specifications, evidence or CI artefacts. Preserve all existing repository security and offline testing rules.
