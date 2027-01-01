# PCI-01 Target architecture and migration

Revision 2, 2026-12-25. Objective, from the [programme charter](../../../.scratch/pci-programme/spec.md): an independently implemented Piarun Cloud
Security, including engine, adapters, rules, data models, tests, templates and reports. Equivalent functions and interoperability are allowed. This
document proposes; it does not authorize work.

## Target

```mermaid
flowchart TD
    subgraph app [Application]
        CLI[Command line] --> SCAN[Scan service]
    end
    SCAN --> PORT{{Provider contract}}
    PORT --> AWS[AWS adapter]
    PORT --> OTHER[Other adapters, optional packages]
    AWS --> INV[(Inventory: typed resources and gaps)]
    OTHER --> INV
    INV --> ENG[Assessment engine]
    RULES[Rules and rulesets] --> ENG
    ENG --> FIND[(Findings with evidence)]
    FIND --> RES[(Results, external schema 1)]
    INV --> RES
    RES --> REP[HTML report]
    RES --> EXP[Exports and comparison]
    OLD[Reader for old reports] --> RES
```

| Module | Responsibility | Rule |
|---|---|---|
| `piarun.model` | Resource, gap, finding, item, evidence | Internal and typed. No provider and no output code |
| `piarun.contracts` | Mapping between the model and the external formats | The only place that knows field names of schema 1 |
| `piarun.engine` | Load rules, evaluate, aggregate | Outcomes: passed, flagged, unknown, not applicable. An error is always unknown |
| `piarun.rules` | Rules as data, rulesets, control mappings, texts | Own format, own texts, public sources named |
| `piarun.providers.*` | Authentication, collection, normalization | Only place with SDK calls. Failures become gaps. One package for each provider |
| `piarun.scan` | Stages, limits, cancellation, exit codes | No provider names |
| `piarun.report` | Results writer, HTML, exports, local viewer | Works from results only, offline, escapes everything |
| `piarun.legacy` | Reader for reports of schema 0 | Written from observed files |

Not needed: services, databases, message queues, plugin frameworks, a web framework.

## Migration

```mermaid
flowchart LR
    subgraph now [Transitional release, GPL-2.0-only]
        SS[ScoutSuite package] --> BR[bridge]
        BR --> PI[piarun package]
    end
    CT[Contract tests] --> SS
    CT --> PI
    PI --> FIN[Independent product]
```

- New code goes to a new package, `piarun`. **It never imports `ScoutSuite`**; a CI check enforces this.
- The inherited program calls new modules through a bridge. The bridge belongs to the old side and is deleted with it.
- Each part goes through the same steps: written contract, contract tests, implementation, both versions side by side on synthetic data, switch
  with a way back, one release of observation, deletion of the old part and of tests that are proven to be replaced.
- The provenance tool counts inherited lines for each phase. After PCI-03 CI lets the number only go down. This shows progress, not independence.
- From PCI-08 there is **one independent distribution**, initially AWS-only. Azure and Kubernetes follow the AWS gate and their own acceptance gates. Deferred providers are not registered, packaged or required. Historical report reading is a data compatibility contract, not a legacy scanner runtime.
| Option | For | Against | Decision |
|---|---|---|---|
| A. Edit inherited files step by step | Smallest steps | The result remains derived from the original; independence cannot be shown | Rejected |
| B. New package beside the old one in this repository | Small steps, rollback, shared tests, one release | Old source is close at hand; the discipline must be enforced | **Chosen by the owner** |
| C. New repository from the start | Clearest record | Two products to maintain, late integration, heavy for one maintainer | Not needed. The Git history stays as it is; it is also evidence |
| D. Complete rewrite, then one switch | No bridge | Long time without a product, no comparison | Rejected |

If stronger separation is wanted, write the parts with much free expression in a separate workspace and import the result with its ledger entry.

### Contracts

**The internal model and the external formats are different things.** The internal model is typed, belongs to `piarun`, and may change with every release. The external
formats are what users, scripts and old reports depend on. One small mapping connects them, so that a change inside does not reach outside.

| External contract | Rule for the whole programme and after it |
|---|---|
| Results schema 1, JavaScript and SQLite | Stays the written format. New fields may be added; no field is renamed, removed or given another meaning. Versions 0 and 1 stay readable |
| New results schema | Only if a need is shown that additions cannot meet. It then needs a decision record, a converter in both directions and the owner's approval |
| Rule IDs | Stay as they are, also when a rule is written anew. No alias table is planned. If a legal review objects to the list as a whole (L-06, L-11), an alias table is the fallback |
| Finding, resource and exception identifiers | Stay. Old exception files work. A content key for items in lists is *added*; an exception that points to a list position is reported |
| Exports | SARIF, OCSF, CSV, JSON lines keep their fields and fingerprints. A better fingerprint is added under a new version name |
| Flags, exit codes, `scout` commands | Stay. New command names are added |
| Report file names | Old names stay readable. New names, if wanted, come in PCI-08 with both accepted |
| Python imports of `ScoutSuite` | Not a promised interface, except `run` and `run_async`. They end with PCI-11, announced one release before |

Existing formats are described from observed files, not from the code that writes them, because of
[paragraph 43 of C-406/10](PCI-01-LICENCE-ASSESSMENT.md#limits-of-the-case-for-this-project).

### Replacements

Prerequisites and tests are in the [roadmap](PCI-01-ROADMAP.md), sizes in the [assessment](PCI-01-COMPONENT-ASSESSMENT.md).

| Replaces | With | Benefit | Rollback | Remaining risk |
|---|---|---|---|---|
| C09 rule engine | `piarun.engine` | Unknown is a real outcome; stable item keys (D-02, D-05) | Flag selects the old engine | Rules that used undocumented side effects |
| C03, C04 provider base | `piarun.providers` runtime | No lost failures (D-01, D-04, D-06); frees 89 local modules | Bridge per service | Authentication cases without tests |
| C05, C06 inherited AWS parts | Collectors and enrichment steps | Fewer files for each new service | Bridge per service | Rare API responses |
| C11 inherited AWS rules | Own rules and texts | Four outcomes for every rule, maintained remediation | Ruleset version | Different judgement from users' habits |
| C14, C15, C16 reporting | `piarun.report` | Atomic files (D-03), one generic renderer, smaller reports | Old renderer reads schema 1 | Details users rely on in old pages |
| C01, C02, C19 application | `piarun.scan`, own packaging | Clear stages, provider extras | Old command stays installed | Scripts that use internals |
| C07, C12 Azure and Google Cloud | New adapters and rules | Supported SDKs, real gaps | Deferred independent implementation | Size of the work |
| C08, C12 other four providers | Decided for each after evaluation | Clear state for users | Deferred independent implementation | Cost against real use |


## Owner decision — Single Independent Distribution (2027-01-01)

The owner supersedes the former two-distribution and legacy-provider availability requirements. AWS, Azure and Kubernetes are the target supported platforms; GCP, Alibaba Cloud, Oracle Cloud and DigitalOcean are planned, not supported in the target distribution. Preserve current working code until the relevant replacement and retirement gates pass. Do not remove historical report data compatibility, mandatory notices, provenance records or existing acceptance gates. Keep any optional upstream reference checkout outside the tracked source tree or under ignored `/.reference/scoutsuite/`; never package, import or commit it. Existing tracked inherited files require explicit removal after dependency and test migration; ignore rules alone do not untrack them. No history rewrite. See tickets 47–49 and the programme charter.
