# Execution, Token & Security Rules
- Language: Always respond in English, even if I write in Russian or another language.
- Style: Be terse; no greetings, filler, or step-by-step narration unless I ask "why". Report results in 1–2 short bullets.
- Edits: Apply patches directly to files; never print full code blocks in chat.
- Context & Search: Use targeted `rg` searches and read specific line ranges (`offset`/`limit`) instead of reading whole files. Batch independent reads in parallel.
- Terminal Caps: Pipe noisy shell/test outputs through `head`/`tail` or filter flags; never dump raw logs into context. Stop and ask after 2 failed fix attempts.
- Exclusions: Never read or scan `.env*`, `*.pem`, `*.key`, `id_rsa*`, `secrets.*`, `*.pcap*`, `*.har`, `*.log`, `*.sqlite*`, `*.db`, `wordlists/`, `node_modules/`, `.git/`, `dist/`, or `build/` unless explicitly instructed.
- Exception to the exclusions (owner, 2026-12-25): PCI provenance tools may read a Git-tracked source file named `secrets.py`, if its full path is listed in `READABLE_SOURCE` of `tools/pci_exclusions.py` after a check that it is source code. Today that is `ScoutSuite/providers/aws/resources/secretsmanager/secrets.py` only. Actual secrets, credentials, environment files, private configuration and customer data stay excluded without exception.
- Security Exception: For security audits, vulnerabilities, exploits, network configs, or risky code changes, briefly explain the threat vector, impact, and remediation without being asked.

# Repository development rules

## Scope and current stage

This repository (`romanoff5/piarun-cloud-security`, product name Piarun Cloud Security) is an independent, solo-maintained multi-cloud security assessment tool based on Scout Suite. The original documentation-only baseline remains historical: see [baseline](docs/modernization/BASELINE.md), [roadmap](docs/modernization/ROADMAP.md), and [offline validation](docs/modernization/OFFLINE_VALIDATION.md). Resume completed work and follow dependencies in the local `ScoutSuite_AWS_Codex_Tasks_Fork.md`. The active scope is set by the owner's latest explicit task (release candidates were retired on 2026-11-03 and the scanner installs from the committed local `main`). Historical Task 00 and M03 handoff limitations no longer apply. Assigned future batches need no per-task sign-offs. Azure and GCP are no longer frozen (owner, 2026-12-26, E-56): SDKs, collectors and security rules may be updated, and those of the other providers where needed. The work follows tickets 50 to 57, in small steps with offline tests; preserve existing interfaces/assets. Record work in [MODERNIZATION_PROGRESS.md](MODERNIZATION_PROGRESS.md).

## Development workflow

- Implement and test locally in this checkout and commit to local `main`. Push to `origin` (after confirming it resolves to `romanoff5/piarun-cloud-security`) only when the owner asks; the owner batches pushes (2026-11-03). Keep the stable scanner installation and unrelated workspaces unchanged.
- Exception for PCI-10A only (owner, 2026-12-29, E-64): [ticket 58](.scratch/pci-01r/issues/58-kubernetes-evaluation.md) may be assigned for isolated development in parallel with AWS, in a separate clone or worktree on `ticket-58` or its approved split-ticket branches. Do not integrate the replacement into `main` before [ticket 49](.scratch/pci-01r/issues/49-aws-gate.md) passes; coordinate shared changes and keep AWS-only artefacts independent. Existing push authorization, hook, branch naming, offline, quality, provenance and acceptance rules stay in force. No implementation is authorized merely by this documentation change.
- The local hook `.git/hooks/pre-push` (owner, 2026-12-26) allows `main` and branches named `ticket-NUMBER`, only to `romanoff5/piarun-cloud-security`, and only if they contain the current `origin/main` and not the old unsanitised history. It refuses tags, other branches and the deletion of `main`. A ticket branch is for a CI run before the merge; delete it on GitHub afterwards. Do not skip the hook with `--no-verify`. Git does not copy hooks, so a new clone does not have it.
- Experiments with shallow clones, history, destructive Git operations or deliberately invalid repository states happen in disposable clones only (owner, 2026-12-25). Never change the history or the shallow state of the working repository for a test; `git fetch --depth` does that too.
- Slow checks and tests run on GitHub, not on the owner's computer (owner, 2026-12-25): start `.github/workflows/targeted.yml` by hand for the checks that a change needs.
- Do not create pull requests or push changes to `nccgroup/ScoutSuite`. Upstream is a read-only reference.
- Do not create PRs per task unless a repository rule requires one or the owner asks. Human review is optional; two human reviews are not a completion or merge requirement. This owner policy supersedes older review requirements in historical modernization notes.
- After change-specific gates pass, integrate validated work into local `main`; when the owner asks for a push, push it and verify the remote SHA. Reconcile existing branches/commits rather than restarting or dropping work. Respect GitHub protection/rulesets; never force-push or bypass controls. No per-task approval is needed for the assigned batch.
- Continue assigned backlog tasks in dependency order. Changed-feature correctness/security failures prevent that feature's default-branch integration: fix them, or push a clearly identified blocked branch and proceed to independent work. Pre-existing unrelated failures, optional external services and untested legacy-provider configurations are recorded limitations, not human-approval gates or passing results.
- Keep offline isolation, license compliance and rollback. No live/cloud/customer assessment or stable-install replacement is authorized. There are no release candidates or GitHub releases: after local gates pass, install the committed local `main` with `scripts/install-fork.ps1` (`-FromOrigin` for the pushed `origin/main`; side by side, with rollback via `scripts/select-scanner.ps1`). No upstream/PyPI publication is authorized.

## Security and data boundaries

- Never use production cloud credentials or customer assessment data for development, examples, fixtures, benchmarks, or CI.
- Initial and default validation must be offline, using synthetic fixtures and mocked API responses. Dependency downloads and public documentation research are separate setup activities; they do not authorize cloud API calls.
- Do not inspect developer credential stores, reuse ambient profiles, invoke cloud CLIs, authenticate through ADC/SSO/managed identity, or probe instance/container metadata. Isolate credential discovery and deny external network access during tests. Mock authentication as well as resource APIs.
- `--local`, `--no-browser`, test markers, skips, and xfails are not network isolation. At the baseline revision, `--local` still authenticates and constructs providers before loading saved data.
- Never execute the default scanner run, a credential-marked test, or `tools/aws_security_hub_export.py` during offline validation. The export tool writes to AWS. An xfail can still execute its body.
- Any later live integration test requires explicit authorization for a named disposable non-production account/project/subscription, allowed operations, regions, cost limits, and cleanup. It must be opt-in, separate from normal tests, and use short-lived least-privilege credentials. No production credentials or customer data are permitted.
- Preserve assessment behavior as read-oriented. Do not add remediation, resource creation, policy changes, secret-value retrieval, or broader permissions implicitly. Review metadata operations such as IAM credential-report generation individually; their names alone do not establish safety.
- Treat resource names, tags, policies, user data, local reports, exceptions, and SDK error messages as untrusted and potentially sensitive. Do not publish generated reports or upload them to telemetry, coverage, issue trackers, or external services. Logs and snapshots must not contain tokens, private keys, secrets, or real identifiers.
- Keep report serving on loopback by default. Do not widen CORS, bind interfaces, disable TLS validation, or suppress authentication checks to make tests pass. SQLite reports may be untrusted; use the restricted data-only decoder and preserve the report viewer's loopback/origin protections.

## Security assessment evidence and report completeness (mandatory)

- Reports are actionable security evidence, not anonymized demo summaries. Preserve the identifiers and descriptive fields necessary to locate, assign, reproduce, prioritize and remediate a finding: account and organization IDs, account/contact e-mail addresses, resource names, full ARNs, regions/partitions, policy identifiers and configuration, status/reason codes, timestamps, tags, and relevant relationships. A maintainer must not silently omit such fields solely because they contain ordinary personal or organizational data.
- For each new or modified AWS resource adapter, document **which API response fields are collected, normalized and displayed**. The default is to retain security-relevant, read-only diagnostic metadata. Exclusions must name a specific security, privacy, schema or performance reason, and be regression-tested. Preserve original semantic values (including original identifiers and timestamps) or a lossless normalized equivalent; do not replace detail with a hash or generic label alone.
- Distinguish normal diagnostic metadata (including contact e-mail addresses) from credentials and secrets. **Never retrieve or expose secret values, access/refresh tokens, private keys, passwords, sensitive credentials, or raw customer content that is not required for the assessment.** Logs, public CI fixtures and examples must remain synthetic. Do not apply blanket PII masking to local assessment reports by default; reports are confidential artifacts and should not be published or uploaded externally.
- Findings must identify affected objects unambiguously and supply the actual observed configuration, status/reason and available fix context. Include linked account/resource identifiers and e-mail where useful. Report templates must HTML-escape untrusted values, preserve offline operation, and never insert raw HTML/JS or make unsolicited external requests.
- Do not silently truncate inventories, strings, nested configuration, tags, identifiers or evidence to make reports smaller. Continue bounded pagination until the backend signals completion whenever practicable. Safety limits are allowed to prevent exhaustion, but they must be justified for expected AWS-scale workloads, documented, surfaced as an **explicit incomplete/partial collection status**, and tested above the former artificial cap. Large results should be streamed/paginated in viewers rather than discarded or falsely marked complete. Avoid fixed, low hard caps that omit normal inventories.
- For every reporting or normalization change, test representative real SDK response shapes with synthetic identifiers, report (JSON/SQLite) preservation, actionable fields in HTML, absence of secrets, secure escaping and correct failure/completeness semantics. Golden fixtures and documentation must be updated to reflect what was intentionally preserved, not to conceal missing evidence.

## Architecture and compatibility

- Preserve the authentication -> provider/facade -> resources -> preprocessing -> rules -> postprocessing -> report boundaries. Keep provider SDK calls inside provider adapters/facades; keep rule evaluation and report rendering usable without cloud access.
- Shared code changes must preserve AWS, Azure, and GCP behavior. Keep the other registered providers importable and avoid accidental support removal. Missing optional/private AWS modules must remain an explicit capability condition rather than silently advertised coverage.
- Preserve CLI flags, exit codes, service selection, report paths/keys, rule identifiers, exception identifiers, stable resource IDs, and programmatic entry points unless a separately documented migration changes them.
- Add schema fields compatibly. Version intentional schema or rule-behavior changes, document old-report handling, and provide explicit migration/rollback behavior. Preserve old reports as immutable fixtures.
- Never turn access denied, unsupported region/service, throttling, malformed data, or a failed collector into a passing security result. Preserve the distinction between empty inventory and incomplete assessment.
- Python 3.14 is the tested runtime (owner, 2026-12-25: no tests with Python 3.11). Keep the code free of syntax that needs more than Python 3.11 until the owner raises `requires-python`. Declare additional supported versions only after their provider and report gates pass; a classifier or Docker base image is not proof of support. See the roadmap for the staged matrix.
- Prefer standard, explicit async lifecycle management and bounded work. Do not introduce event-loop monkeypatches, shared credential-insensitive client caches, implicit global state, or unbounded retry/task creation.

## Development practice

- Replace only what is left of the original Scout Suite; never write the owner's own code a second time (owner, 2026-12-26, E-47). Before you plan or start a rewrite, look where the file comes from: `git log --diff-filter=A` and the comparison with the upstream revision in `CHANGES.md`. Own code, own rules and what was already replaced are moved, split or repaired where a ticket needs it, and keep their tests.
- Read relevant code, tests, and the baseline before changing a subsystem. Use small, reviewable changes tied to a roadmap item and a concrete behavior contract.
- Keep collection, normalization, rule semantics, dependency upgrades, and frontend changes in separate increments where practical. Do not combine a large formatting sweep with behavior changes.
- Use an isolated environment; never modify global packages to accommodate the repository. Preserve the existing style and 127-character line convention for touched Python code. Add focused typing where it clarifies an interface; do not require a repository-wide typing rewrite.
- Select maintained dependency versions using current upstream documentation, compatibility checks, and advisory review. Security updates of Azure/GCP packages do not wait for the migration (E-56). Do not blindly unpin Azure/GCP packages, replace the flat requirements with untested extras, or upgrade every SDK at once.
- Do not hand-edit bundled minified libraries or overwrite `includes.zip` without a reproducible asset manifest/build process, license review, and report regression evidence.
- Preserve unrelated workspace changes. Never include credentials, generated assessments, local virtual environments, temporary test outputs, or package caches in commits.

## Code quality and architecture ratchet (mandatory)

Apply these repository-wide rules to new work, including PCI. Read the [PCI programme charter](.scratch/pci-programme/spec.md) for PCI-specific provenance requirements. Existing security, offline, compatibility, provider-change and acceptance rules take precedence; this section does not authorize unrelated refactoring.

- New handwritten Python, JavaScript/TypeScript, CSS, HTML templates, scripts and test source files must not exceed 200 physical lines (including comments and blank lines). Aim for 100–150. Count physical lines consistently, including a final unterminated line. Generated files, unmodified vendored assets, declarative data, lockfiles, fixtures and documentation are excluded from this size metric only; do not disguise executable logic as data or generated code.
- Aim for functions of 10–30 lines and classes below 100 lines. Maximum function/method span 50 lines, class span 150 lines, cyclomatic complexity 10, cognitive complexity 15, nesting depth 4 and five explicit parameters (excluding self/cls). Prefer lower complexity. Apply language-appropriate, documented measurement definitions; do not pretend unsupported metrics were measured. Preserve the existing Python 127-character line limit.
- For existing violations, establish a reproducible baseline and ratchet by file and symbol: no new violations and no worsening of existing ones, including renamed or moved code. Reduce debt when relevant and safe. Do not force unrelated legacy/provider changes or delete tests to meet limits. Any unavoidable exception must identify the exact path/symbol, metric, reason, alternatives, owner approval, tracking ticket and expiry/review condition. No blanket exemptions for new code.
- Prefer cohesive modules, single responsibility, explicit dependency direction, composition, pure functions where useful, typed boundary contracts and dependency injection at external I/O boundaries. Keep SDK calls in adapters, assessment logic separate from rendering, and the new piarun package independent of inherited implementation. Avoid circular imports, hidden global state, wildcard imports, god objects, speculative frameworks and unnecessary abstractions.
- Use clear domain names, explicit units and stable identifiers. Avoid magic values, duplicated business/security logic and boolean flag combinations that obscure behaviour. Use structured configuration and validated models where justified; never introduce a generic helper merely to reduce line counts. Comments explain rationale and invariants; public interfaces document contracts, errors and side effects.
- Handle errors explicitly; never swallow exceptions or convert incomplete data into success. Preserve actionable evidence, deterministic ordering, bounded concurrency, cancellation, resource cleanup and atomic persistence where applicable. Keep secure defaults and least privilege; no new network or credential access in offline tests.
- Test observable behaviour, not implementation details alone. Add independent expected outcomes, negative/error/boundary cases and regression tests for fixes. Preserve existing tests until equivalent or stronger coverage is demonstrated. Measure coverage and complexity with reproducible tools; establish baseline before setting numerical coverage gates. No coverage gaming, artificial splitting, compressed statements, deleted comments, weakened assertions or broad suppressions.
- Prefer existing maintained dependencies and tooling. New dependencies require a concrete benefit, compatibility, licence and advisory review. Avoid duplicate libraries, unnecessary services and new paid CI requirements. Keep builds reproducible and performance claims measured against representative synthetic workloads.
- For each implementation slice, review the diff for architecture, security, correctness, provenance, compatibility, tests and unnecessary changes. Record checks, violations, exceptions and residual risks in the task acceptance evidence. Use small reversible commits; preserve concurrent work.
- At the next eligible planning/implementation checkpoint, inventory existing violations and propose a lightweight local/CI architecture ratchet using existing tooling where practical. Include self-tests for the checker, explicit exclusions and baseline integrity, rename handling and no silent baseline refresh. Integrate it through an approved task without weakening existing gates or interrupting in-flight work. For file size and Python metrics the gate exists since 2026-12-25 (`tools/architecture_ratchet.py`, see [docs/architecture-ratchet.md](docs/architecture-ratchet.md)); run it before a commit. Check everything else, such as JavaScript functions and dependency direction, by hand and record it; do not claim a CI gate for it.

## Testing requirements

- For documentation-only work, validate links, evidence, Markdown, and the diff; do not add implementation-shaped tests. Record any baseline checks actually run and their limitations.
- Before implementation, establish the Phase 1 offline harness. Until then, use only an audited allowlist with an explicit network/credential guard, such as the procedure in [OFFLINE_VALIDATION.md](docs/modernization/OFFLINE_VALIDATION.md). Do not assume bare `pytest` is safe.
- Test behavior changes with meaningful synthetic cases at the changed boundary. AWS adapters should use botocore `Stubber` or strict mocks; Azure SDK operations and Graph HTTP transports must be mocked; GCP ADC, discovery, HTTP, and gRPC transports must be mocked. Do not stub away the normalization/rule logic under test.
- Every changed security rule needs vulnerable, secure, absent/unsupported, and collection-error cases as applicable, with expected resource IDs and finding severity/counts. Missing fixtures must fail a declared coverage gate rather than silently count as coverage.
- Async tests must execute and await their bodies. Use an async-aware test runner or `IsolatedAsyncioTestCase`; test repeated invocation, cancellation, empty inputs, concurrency bounds, and cleanup where lifecycle code changes.
- Shared runtime, schema, dependencies, rule engine, or report changes require AWS, Azure, and GCP offline contract tests. Provider-only changes still require shared smoke tests and unaffected-provider imports. Add packaging and installed-wheel checks for package changes.
- Report changes require JSON/SQLite round trips, sanitized deterministic fixtures, exceptions, escaping of hostile strings, offline browser smoke tests, and all three provider templates. Browser tests must deny external requests, including CDN resources.
- Run the smallest relevant checks first, then the required cross-provider gates. Record exact commands, interpreter and resolved dependency versions, failures, skips, and known warnings. A missing environment is a limitation, not a passing result.
- Do not weaken assertions, blanket-ignore warnings, silently regenerate golden files, broaden xfails, or reduce supported-provider coverage to obtain green CI. Any temporary exception needs a narrow scope, reason, owner, tracking item, and expiry condition.

## Incremental change management

- Each implementation slice must name its roadmap item, describe before/after behavior, list affected providers/permissions and tests, and document compatibility/rollback. PR creation is not a completion requirement.
- Follow dependency order and phase acceptance criteria in [ROADMAP.md](docs/modernization/ROADMAP.md). A phase is complete only when its observable exit criteria pass; partial coverage must be reported explicitly.
- Prefer reversible adapters and additive schemas over parallel rewrites. Use opt-in capability flags for new services or changed semantics until their offline gates pass. Delete legacy paths only after their replacements and old-report compatibility are verified.
- Keep the baseline revision and historical results intact. Add dated progress notes/evidence rather than rewriting the historical baseline as though the old behavior never existed.
- Follow the workflow in `CONTRIBUTING.md`. Shared changes still require AWS/Azure/GCP preservation evidence. A change of an Azure or GCP file or dependency is named in `tests/test_m07_deferred_provider_preservation.py`, so that no change happens by accident. For every task record the implementation commit, pushed branch SHA, default-branch integration SHA (or technical reason not integrated), checks and limitations in `MODERNIZATION_PROGRESS.md`. Human approvals and upstream maintainers are not blockers; changed-feature technical failures remain integration blockers.

# Token & Security Rules
- Be extremely concise; no greetings, filler, or step-by-step explanations unless I ask "why".
- Edit files directly; never print full code blocks in chat.
- Report results in 1–2 short bullets.
- Read only the exact files needed; never scan .env*, *.pem, *.key, id_rsa*, secrets.*, *.pcap*, *.log, *.sqlite*, *.db, 
ode_modules/, .git/, dist/, or uild/ unless explicitly instructed.
- Security Exception: For security audits, vulnerabilities, exploits, network configs, or risky changes, briefly explain the threat vector, impact, and fix without being asked.

## Agent skills

### Issue tracker

New specs and tickets are markdown files under `.scratch/<feature>/` in this public repository, not GitHub issues. Before writing or picking up one, read `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels, as a `Status:` line in each ticket. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context. Before naming a concept in code, rules, report texts or documentation, take the term from [GLOSSARY.md](GLOSSARY.md). See `docs/agents/domain.md`.
