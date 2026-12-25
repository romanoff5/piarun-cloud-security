# PCI-01 Target architecture and migration

Objective, from the [programme charter](../../../.scratch/pci-programme/spec.md): an independently implemented Piarun Cloud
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
    FIND --> RES[(Results, versioned schema)]
    INV --> RES
    RES --> REP[HTML report]
    RES --> EXP[Exports and comparison]
    OLD[Reader for old reports] --> RES
```

| Module | Responsibility | Rule |
|---|---|---|
| `piarun.model` | Resource, gap, finding, item, evidence, results | No provider and no output code. Versioned schema |
| `piarun.engine` | Load rules, evaluate, aggregate | Outcomes: passed, flagged, unknown, not applicable. An error is always unknown |
| `piarun.rules` | Rules as data, rulesets, control mappings, texts | Own format, own texts, public sources named |
| `piarun.providers.*` | Authentication, collection, normalization | Only place with SDK calls. Failures become gaps. One package for each provider |
| `piarun.scan` | Stages, limits, cancellation, exit codes | No provider names |
| `piarun.report` | Results writer, HTML, exports, local viewer | Works from results only, offline, escapes everything |
| `piarun.legacy` | Old report reader and rule ID aliases | Written from the documented format. Removed when no longer needed |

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
- Each part goes through the same steps: written contract, implementation, contract tests, both versions side by side on synthetic data, switch
  with a way back, one release of observation, deletion of the old part.
- The provenance tool counts inherited lines for each phase. **CI lets the number only go down.**

### Alternatives

| Option | For | Against | Decision |
|---|---|---|---|
| A. Edit inherited files step by step | Smallest steps | The result remains derived from the original; independence cannot be shown | Rejected |
| B. New package beside the old one in this repository | Small steps, rollback, shared tests, one release | Old source is close at hand; the discipline must be enforced | **Recommended** |
| C. New repository from the start | Clearest record | Two products to maintain, late integration, heavy for one maintainer | Not needed. The Git history stays as it is; it is also evidence |
| D. Complete rewrite, then one switch | No bridge | Long time without a product, no comparison | Rejected |

If stronger separation is wanted, write the parts with much free expression in a separate workspace and import the result with its ledger entry.
If the owner prefers C, decide before PCI-04; that is the cheapest moment.

### Contracts and compatibility

| Contract | During the transition | Final |
|---|---|---|
| Flags, exit codes | Unchanged | Own command; old name as an alias until PCI-11 |
| Results schema 1 | Still written, converted from the new model | Schema 2 only; old reports open through the reader |
| Rule IDs | Unchanged | Own IDs with an alias table, so comparison and exceptions continue |
| Item paths | Kept in old results | Content-based keys; exceptions are converted, and one that cannot be matched is reported |
| Exports | Fingerprints unchanged | A change is announced once with a mapping |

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
| C07, C08, C12 other providers | New adapters, or removal | Supported SDKs, real gaps | Last release with the old adapter | Cost against real use |
