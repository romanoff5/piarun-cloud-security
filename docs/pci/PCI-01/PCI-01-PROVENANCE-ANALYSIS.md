# PCI-01 Provenance analysis

Revision 3, 2026-12-25; all numbers follow the [reconciliation](PCI-01R-RECONCILIATION.md) under the [programme charter](../../../.scratch/pci-programme/spec.md).
Data: [PCI-01-PROVENANCE-INVENTORY.csv](PCI-01-PROVENANCE-INVENTORY.csv), one row for each of the 2,262 tracked files, and the
[metrics](PCI-01-METRICS.json) made from it. The numbers show how text and structure correspond to Scout Suite. They are not proof of authorship, ownership or independence.

## Baseline

| Item | Value |
|---|---|
| Audited commit | `f8b62485ef359745e78189daf93564a1954c76c1`, branch `main`, equal to `origin/main` |
| Tree | `52a4e120b87de385bc2cf306172f655ca5ce634e` |
| Remote | `romanoff5/piarun-cloud-security` |
| Working tree at the start | Clean. The local branch was two documentation commits behind and was fast-forwarded. No concurrent work was found or changed |
| Upstream reference | `7909f2fc6186063e5c9e7ddef8c4d7d1072c8f3d`, `nccgroup/ScoutSuite` `master`, 2024-05-10, version 5.14.0 |
| Why this reference | It is a direct ancestor of the audited commit and was the head of upstream `master` when checked. No heuristic was needed |
| Later upstream work | `develop` at `8f93db3c6` is 7 commits ahead and changes 75 files. None of those versions is identical to a local file, so no import was found |
| Local history | 686 commits after the reference, the first on 2026-10-31. 767 files added, 316 modified, 3 deleted |

Uncertainty: the repository was moved and its history cleaned before publication. Some commit IDs in older documents no longer exist. Upstream
has no tag for 5.14.0; its last tag is in the 5.13 series.

## Method

```text
python -B tools/pci_provenance.py --audited f8b62485e --csv FILE --json SUMMARY
python -B tools/pci_metrics.py --audited f8b62485e --inventory FILE --provenance SUMMARY --output METRICS
```

Both need a full clone, read Git objects only and take about two minutes. Lines are non-blank lines.

1. Compare each file with the reference: same blob, moved blob, or same content after formatting is removed (syntax tree for Python, sorted
   keys for JSON).
2. For the rest, `git blame -w -M -C -C` between the two trees, without the excluded paths, counts the lines that come from the reference, including
   moved and copied lines.
3. A second, independent count compares the two versions of a file with a sequence matcher. For production it gave 3% fewer lines.
4. New files are compared with every upstream file of the same type, to find copies that blame missed.
5. Python functions are compared by syntax tree across all files.

| Category | Rule | Confidence |
|---|---|---|
| P1 original | Identical, moved, or only reformatted | High |
| P2 modified | At least 50% of the upstream file's lines are still there, or at least 50% of a new file was copied | Medium between 35% and 65%, or for new files |
| P3 redesigned | Same path, less than 50% of the upstream lines left | Medium between 35% and 65% |
| P4 local | New path, or a rule with its own texts and conditions, without notable copied or similar content | High, or medium when some lines are similar |
| P5 third-party, P6 generated | Listed in the tool with the reason | High |
| P7 uncertain | A new file with 20-50% copied lines, or 60% similar to an upstream file, or a file that could not be read | Low or unknown |

Limits: blame credits the last change of a line, so a rewritten line that repeats an upstream idea counts as local. Short lines prescribed by a
framework or by the rule format look alike. One file, `docker/.env`, matches the repository's
do-not-read list. It was compared by blob ID only. `resources/secretsmanager/secrets.py` is source code and is read under a [narrow exception](PCI-01R-RECONCILIATION.md#excluded-paths).

## Result

Production is `ScoutSuite/` and `scout.py`. Of 145,972 production lines, 51,566 are third-party data (almost all of it the AWS IP range
list). **Of the other 94,406 lines, 58,107 (62%) come from upstream.**

| Category | Production files | Lines | From upstream | Test files | Lines | From upstream |
|---|---:|---:|---:|---:|---:|---:|
| P1 original | 1,100 | 34,292 | 34,292 | 58 | 806 | 806 |
| P2 modified | 263 | 30,463 | 22,903 | 6 | 598 | 568 |
| P3 redesigned | 12 | 1,066 | 286 | 5 | 564 | 23 |
| P4 local | 442 | 28,463 | 590 | 177 | 30,319 | 214 |
| P7 uncertain | 8 | 122 | 36 | 0 | 0 | 0 |
| Counted | 1,825 | 94,406 | 58,107 (62%) | 246 | 32,287 | 1,611 (5%) |
| P5 third-party | 2 | 51,566 | - | 0 | 0 | - |
| P6 generated | 0 | 0 | - | 3 | 1,960 | - |

Documentation, tools, CI and packaging: 186 files, 13,693 lines, of which 1,219 come from upstream (236 of them are the license text).
Confidence over all files: 2,128 high, 125 medium, 9 low.

Python functions in production:

| State | Functions | Lines |
|---|---:|---:|
| Unchanged upstream | 1,158 | 12,034 |
| Modified, at least half of the upstream body left | 186 | 3,949 |
| Rewritten under the same name | 38 | 1,054 |
| New | 891 | 19,050 |

### Where the inherited code is

| Component | Lines | From upstream |
|---|---:|---:|
| AWS provider with its rules | 41,923 | 37% |
| Core: command line, orchestration, rule engine, evidence | 7,632 | 36% |
| Shared provider base | 700 | 90% |
| Report: shared part and AWS pages | 10,874 | 55% |
| Azure, with rules and pages | 8,703 | 99% |
| Google Cloud, with rules and pages | 9,162 | 100% |
| Kubernetes, with rules and pages | 10,602 | 99% |
| Alibaba Cloud, DigitalOcean, Oracle Cloud, with rules and pages | 4,810 | 100% |

**Azure and Google Cloud hold 17,786 upstream
lines and the four smaller providers 15,380. Together that is 57% of all inherited production lines.**

### Inherited code on the critical path

| Step of a scan | File | Category | Lines from upstream |
|---|---|---|---:|
| Command line | `core/cli_parser.py` | P2 | 88% |
| Orchestration | `__main__.py` | P2, medium | 32% |
| Provider base, child collection | `providers/base/provider.py`, `resources/base.py` | P2 | 87-90% |
| AWS preprocessing | `providers/aws/provider.py` | P2 | 88% |
| Rule loading | `core/ruleset.py`, `core/rule.py` | P2, P1 | 76-100% |
| Rule evaluation | `core/processingengine.py` | P2 | 41% |
| Conditions and traversal | `core/conditions.py`, `core/utils.py` | P2 | 98-99% |
| Results and HTML | `output/result_encoder.py`, `output/html.py` | P2 | 60-64% |
| Viewer | `inc-scoutsuite/scoutsuite.js` | P2 | 95% |
| Run context, limits, collection gaps | `core/run_context.py` | P4 | 0% |
| Evidence policies | `core/rule_evidence.py` | P4 | 0% |

A scan of any provider still passes through inherited code at every main step except the run context and the evidence policies.

### Local code is not yet separate code

139 local Python modules contain code (18,293 lines).

| Group | Modules | Lines |
|---|---:|---:|
| Import no upstream-derived module | 50 | 7,895 |
| Import at least one | 89 | 10,398 |

Most of these imports go to five small modules: `providers/utils.py` (61 modules), `aws/facade/utils.py` (32), `aws/resources/base.py` (31),
`aws/resources/regions.py` (20) and `aws/facade/basefacade.py` (18). Another 2,283 lines of new functions are inside P2 files.

P4 therefore means "written here", not "independent". Local code was written next to the inherited code, for its interfaces, by contributors
who could read it. The [roadmap](PCI-01-ROADMAP.md) requires a review before P4 code is reused in the independent product.
