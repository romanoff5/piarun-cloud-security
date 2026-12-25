# PCI-01 Component assessment

Revision 2, 2026-12-25; figures as in the [reconciliation](PCI-01R-RECONCILIATION.md). Each component has two decisions, because the [programme charter](../../../.scratch/pci-programme/spec.md) asks for a completely
independent implementation:

- **End state** follows from provenance. Upstream-derived content is `REPLACE`. Local content is `RETAIN` after a provenance and quality check.
- **Until then** follows from engineering quality. `RETAIN` here means "sound, do not rewrite early"; it does not mean "keep forever".

The [inventory](PCI-01-PROVENANCE-INVENTORY.csv) has both for every file, in `disposition` and `interim`, with the phase of the
[roadmap](PCI-01-ROADMAP.md). `D-` numbers are in the [architecture document](PCI-01-CURRENT-ARCHITECTURE.md#data-integrity).

## Decisions

"Upstream" is the number of surviving upstream lines of all lines of the component, without third-party files.

| ID | Component | Upstream | Until then | End state | Phase | Evidence and benefit |
|---|---|---:|---|---|---|---|
| C01 | Command line | 410 of 542 | RETAIN | REPLACE | PCI-08 | Works, and flags are a contract. Little gain alone, so it moves with the orchestration |
| C02 | Orchestration, run context | 289 of 1,278 | REFACTOR | REPLACE; `run_context.py` RETAIN | PCI-08 | One function of 443 lines with AWS stages and 50 parameters in six places. Replacement gives named stages with one error rule |
| C03 | Provider base, helpers | 1,317 of 1,582 | REFACTOR | REPLACE | PCI-05 | D-01, D-04, D-06; 61 local modules depend on its helpers. Replacement frees most local AWS code |
| C04 | Authentication | 379 of 382 | RETAIN | REPLACE | PCI-05 | Small and stable. Sensitive: needs tests for every credential source first |
| C05 | AWS facades and resources | 5,064 of 20,158 | RETAIN | REPLACE the inherited 25%, RETAIN the rest | PCI-05 | Best tested area. Local modules mostly need a new base class, not a rewrite |
| C06 | AWS preprocessing | 805 of 913 | REFACTOR | REPLACE | PCI-05 | One class joins many services in fixed order. Replace with one enrichment step for each topic |
| C07 | Azure and GCP adapters | 6,082 of 6,143 | DEFER | REPLACE | PCI-09A, PCI-09B | Old SDKs, only 4 test files for Azure and 3 for GCP, no recorded collection gaps |
| C08 | Kubernetes, Alibaba, Oracle, DigitalOcean | 3,416 of 3,417 | INVESTIGATE | Decided for each provider after evaluation; nothing is removed without explicit approval | PCI-10A to PCI-10D | No test imports them. Real use is unknown |
| C09 | Rule engine | 1,210 of 1,431 | REFACTOR | REPLACE | PCI-04 | D-02, D-05. Conditions return only true or false. An own engine can return "unknown" and stable item keys |
| C10 | Evidence, cards, comparison, replay | 0 of 3,206 | REFACTOR `rule_evidence.py`, RETAIN the rest | RETAIN after review | PCI-04 | Strongest local asset. One file of 1,477 lines changes with almost every rule; split it by service |
| C11 | AWS rules, rulesets, catalogs | 9,669 of 17,910 | RETAIN | REPLACE 166 files, resolve 1, RETAIN 200 after review | PCI-06 | Of 294 rule files enabled by default, 183 are local and 111 derived. Behaviour is covered by evidence policies |
| C12 | Rules of other providers | 18,708 of 18,716 | DEFER, INVESTIGATE | As C07 and C08 | PCI-09A to PCI-10D | 378 rule files enabled by default, none with an evidence policy; 295 of all 431 rule files have no remediation |
| C13 | Attack paths, coverage matrix | 0 of 2,746 | RETAIN | RETAIN after review | PCI-05 | Local, tested with golden data, no inherited imports |
| C14 | Results encoder, HTML writer | 272 of 447 | REFACTOR | REPLACE | PCI-07 | D-03, D-08. An atomic writer with a checked schema removes both |
| C15 | Viewer, templates, styles | 10,357 of 15,129 | REFACTOR | REPLACE | PCI-07 | The design is local, but 95% of the lines of the main script and 72% of the template lines are inherited. One generic renderer can replace most of the 283 partial templates |
| C16 | Report server | 108 of 257 | RETAIN | REPLACE | PCI-07 | Hardened and tested |
| C17 | Bundled web libraries | third-party | RETAIN | RETAIN, or drop with the new viewer | PCI-07 | Permissive licenses, recorded hashes |
| C18 | Tests, tools, CI | 2,142 of 38,558 | RETAIN | REPLACE 83 files, each only after proof of equal coverage; RETAIN 204 | PCI-02 | Valuable, but bound to internals: see [readiness](PCI-01-REGRESSION-READINESS.md) |
| C19 | Packaging, containers, install scripts | 406 of 1,483 | RETAIN; INVESTIGATE `docker/` | REPLACE 27 files, resolve 1 | PCI-08 | Containers have a [notice question](PCI-01-LICENCE-ASSESSMENT.md#open-questions) |
| C20 | Documentation | 46 of 7,663 | RETAIN | REPLACE 2 files | PCI-11 | Almost all local |

Provider support as the code and tests show it:

| Provider | State | Reason |
|---|---|---|
| AWS | Supported, developed | Coverage matrix, evidence policies, preflight, 129 test files. New services were tested offline only |
| Azure, GCP | Partial, frozen, strategic for the future | Characterization tests and a preservation gate; no evidence policies |
| Kubernetes, Alibaba Cloud, Oracle Cloud, DigitalOcean | Historical | Registered and importable, no own tests |

## What must not be rewritten

- **At all:** local code that needs no inherited module: evidence policies, evidence cards, attack paths, coverage matrix, comparison, snapshots,
  replay, run context. Review it and move it.
- **Early:** the hardened report server, the safe SQLite reader, AWS collectors with tests, and authentication. Replace them only when their
  phase has contract tests.
- **By editing in place:** any inherited file. Edits turn P1 into P2 or P3 and never into independent code.

## Priority

Scores from 1 to 5 say how much replacement or refactoring would help; 5 is most. Weights: architecture 25%, reliability 20%, testability 15%,
coupling 15%, extensibility 10%, maintenance 10%, provenance 5%. They are judgements based on the evidence above. A difference below 0.3 has no
meaning. Effort is relative (S to XL). Effort and migration risk are not part of the score.

| Component | Arch. | Rel. | Test. | Coupl. | Ext. | Maint. | Prov. | Score | Effort | Migration risk |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| C03 Provider base and shared helpers | 4 | 5 | 4 | 5 | 4 | 3 | 4 | **4.25** | M | High |
| C09 Rule engine | 4 | 5 | 3 | 5 | 5 | 3 | 4 | **4.20** | L | High |
| C12 Rules of the other providers | 3 | 5 | 5 | 4 | 3 | 4 | 5 | **4.05** | XL | Medium |
| C06 AWS preprocessing (`provider.py`) | 5 | 3 | 3 | 4 | 4 | 4 | 4 | **3.90** | L | High |
| C07 Azure and GCP adapters | 3 | 4 | 5 | 4 | 3 | 4 | 5 | **3.85** | XL | High |
| C08 Kubernetes, Alibaba, Oracle, DigitalOcean adapters | 3 | 4 | 5 | 4 | 2 | 4 | 5 | **3.75** | L | Medium |
| C02 Orchestration, run context | 4 | 4 | 3 | 3 | 4 | 4 | 3 | **3.65** | L | High |
| C15 Viewer, templates, styles | 4 | 3 | 3 | 4 | 3 | 4 | 4 | **3.55** | XL | Medium |
| C14 Results encoder, HTML writer | 3 | 5 | 2 | 3 | 3 | 2 | 3 | **3.15** | M | Medium |
| C18 Tests, tools, CI | 3 | 3 | 3 | 3 | 2 | 3 | 1 | **2.80** | L | Low |
| C10 Evidence, cards, comparison, replay | 4 | 2 | 1 | 2 | 4 | 4 | 1 | **2.70** | M | Medium |
| C05 AWS facades and resources | 3 | 2 | 2 | 3 | 3 | 3 | 3 | **2.65** | XL | High |
| C11 AWS rules, rulesets, catalogs | 2 | 2 | 2 | 3 | 3 | 3 | 3 | **2.40** | XL | Medium |
| C04 Authentication | 2 | 2 | 3 | 3 | 2 | 2 | 4 | **2.40** | M | High |
| C01 Command line | 2 | 2 | 2 | 3 | 2 | 2 | 4 | **2.25** | M | Medium |
| C19 Packaging, containers, install scripts | 2 | 2 | 2 | 2 | 2 | 2 | 3 | **2.05** | M | Medium |
| C16 Report server | 2 | 2 | 2 | 2 | 2 | 2 | 3 | **2.05** | S | Low |
| C13 Attack paths, coverage matrix | 2 | 2 | 1 | 1 | 2 | 3 | 1 | **1.75** | S | Low |

C17 and C20 were not scored.

The order of work differs from the score for two reasons. The rule engine and the provider base come first because others depend on them. The rules
and adapters of other providers score high but wait: AWS has priority, their SDK work is deferred, and they have few tests. Confirmed defects do not wait
for any replacement; they are repaired in PCI-02A.
