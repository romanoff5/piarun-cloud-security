# PCI-01R Reconciliation of figures and evidence

Date: 2026-12-25. [Specification](../../../.scratch/pci-01r/spec.md), [charter](../../../.scratch/pci-programme/spec.md).

**One source for all figures** that count files, lines, rules, tests and imports, unless a line below names another: [PCI-01-METRICS.json](PCI-01-METRICS.json), made from the [inventory](PCI-01-PROVENANCE-INVENTORY.csv). All figures describe commit
`f8b62485e`, not later commits.

```text
python -B tools/pci_provenance.py --audited f8b62485e --csv docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv --json SUMMARY
python -B tools/pci_metrics.py --audited f8b62485e --inventory docs/pci/PCI-01/PCI-01-PROVENANCE-INVENTORY.csv --provenance SUMMARY --output docs/pci/PCI-01/PCI-01-METRICS.json
```

## Why revision 2 has other numbers

Revision 1 searched for copied lines with `git blame -C -C` over the real history. That search may read any file of a commit, also files that `AGENTS.md` excludes.
Revision 2 compares two temporary commits, upstream and audited, from which the excluded paths were left out. Git cannot read what is not there. The comparison is also direct:
a line that was removed and later added again unchanged now counts as upstream.

| Figure | Revision 1 | Revision 2 | Reason |
|---|---:|---:|---|
| Upstream lines in production | 57,655 (61.2%) | 58,086 (61.6%) | 362 of the 431 are in two rulesets, `default.json` and `detailed.json`, whose lines had been moved in the history |
| Upstream lines in tests | 1,647 | 1,611 | Same |
| Files whose count changed | - | 104 | Mostly by 1 or 2 lines |
| Category changed | - | 1 | `aws-compliance-policy-2026-11.json`: P7 to P4 |
| Confidence high, medium, low, unknown | 2,134, 117, 10, 1 | 2,127, 125, 9, 1 | More new files have a few lines in common with upstream |
| Files to replace or resolve | 1,497 | 1,496 | The ruleset above |
| Upstream lines in them | 59,490 | 59,871 | Same |
| Share up to PCI-08 | 44% (44.2%) | 44.5% | Same |
| AWS rule files to replace, resolve, check | 166, 2, 199 | 166, 1, 200 | The ruleset above |

No function counts changed. The conclusion of PCI-01 did not change.

## Denominators

Different figures in the documents are right for different questions:

| Figure | Counts | Use |
|---|---|---|
| 193,763 lines in 2,262 files | All tracked files | Completeness |
| 145,823 lines in 1,827 files | Production, `ScoutSuite/` and `scout.py` | - |
| 94,257 lines in 1,825 files | Production without third-party data and generated files | **Denominator of "62% inherited"** |
| 58,086 upstream lines | Lines from upstream in those 1,825 files, in every category | **Numerator of "62% inherited"** |
| 57,496 upstream lines in 1,383 files | Only production files that must be replaced or resolved (P1, P2, P3, P7) | Production part of the roadmap |
| 590 upstream lines | Upstream lines inside local production files (P4) | Explains 58,086 - 57,496. Checked in the review of local code |
| 2,375 upstream lines in 113 files | Tests, tools, packaging, documents that must be replaced | Rest of the roadmap |
| **59,871 upstream lines in 1,496 files** | 57,496 + 2,375 | **Size table of the roadmap** |
| 56,024 lines | Upstream lines by last author, over the whole history, without copy detection and local files. From `tools/pci_provenance.py --authors`, not in the metrics file | Number of possible right holders only |
| 56,110 lines | Second method for production, sequence matching, revision 1 | Cross-check: 3% below |

Revision 1 also said that 145,745 lines were production. That was wrong: it is the sum of 94,257 and 51,566, which is 145,823.

"58% of inherited lines belong to other providers" used the first numerator. In revision 2: 33,166 of 58,086 are 57% of the inherited production lines, and 55% of the
59,871 lines of the roadmap. Both are now named with their denominator.

### Rules

| Figure | Counts |
|---|---|
| 338 | AWS rule files |
| 336 | AWS rule files listed in the default ruleset, enabled or not. CI counts "317 untested" against this: 336 - 19 with whole-chain fixtures |
| 294 | AWS rule files enabled in the default ruleset. All have an evidence policy |
| 341 | Enabled entries; one file can have several |
| 147 | Inherited AWS rule files: 36 unchanged, 109 modified, 2 redesigned |
| 111 | Inherited and enabled by default. The other 36 are the unchanged ones |
| 191, 183 | Local AWS rule files, and those enabled by default |
| 166 | AWS files to replace in PCI-06: 147 rules, 4 rulesets, 15 condition and filter files |
| 200 | Local AWS rule, ruleset and catalog files to check: 191, 3 and 6 |
| 431 | Rule files of the other six providers; 295 have no remediation |
| 378 | Of these, enabled by default (388 entries). None has an evidence policy |

"Untested" in CI means "without a case from collection to report". Many of these rules have rule-level tests.

### Tests

| Figure | Counts |
|---|---|
| 2,601 and 35 | Test cases and subtests that pytest ran in each CI job |
| 171, 167 | Python files directly in `tests/`; test modules among them |
| 152, 89 | Of the 171: files that import scanner modules; files that patch objects |
| 31 | Verified cases from collection to report: AWS 23, Azure 4, Google Cloud 4 |
| 129, 4, 3 | Test files that name AWS, Azure and Google Cloud provider code. The other providers: 0 |

### Imports

Revision 1 used an uncommitted script with a looser definition: 661 modules, 1,641 imports, 36 inside functions. The committed tool counts distinct pairs of modules without the
one excluded file: 660 modules, 1,646 pairs at module level, 28 more only inside functions. Use counts of single modules are lower by one for the same reason. The figures for local
code did not change: 139 modules, 89 with inherited imports, 50 without.

## Contradictions found and settled

| Where | Was | Now |
|---|---|---|
| Roadmap, assessment | Reporting effort L in one, XL in the other; tests M and L | PCI-07 XL, PCI-02 L |
| Regression readiness | Read as if every gate ran in all four CI jobs | Gate table for each job, below |
| Regression readiness, roadmap | Inherited tests are replaced in PCI-02 | Contract tests are added first; old tests go only after proof |
| Roadmap | Records start in PCI-03, although PCI-02 already creates independent tests | Minimum governance is the first ticket of PCI-02 |
| Architecture, D-01 | "A child collector fails" | Only while it is *created*. Failures while it runs, and failures of a whole service, are recorded |
| Architecture, D-05 | Effect on exceptions was inferred | Run: an exception for port 22 hid port 3389 after a reorder |
| Architecture, D-03 | Loss of the older file was inferred | Run: 129 bytes became 22 |
| Architecture, D-08 | Possible wrong characters | Not reproduced: results are pure ASCII, HTML stays valid UTF-8. Low, to be closed in PCI-02A |
| Target architecture | Results schema 2 only; new rule IDs with aliases | Schema 1 and rule IDs stay as external contracts |
| Licence assessment, risks | L-02 concerns containers | It concerns the public repository and source distributions too |
| Licence assessment | Judgment not read | Read in full, with paragraph numbers |
| Acceptance report | "Reproducible metrics: PASS" | Only partly true in revision 1: counts of rules, imports and tests came from uncommitted scripts. Now true |
| Analysis | 13,694 lines in documentation, tools, CI and packaging | 13,693; a copying error, the measurement did not change |
| Assessment | 309 templates | 283 partial templates |
| Acceptance report | Full CI not run | Passed on the published commit |

## CI evidence

Run [51797309974](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51797309974) for `16452018d`, the published PCI-01 commit: all four jobs passed, each with 2,601 tests, 35 subtests
and no warnings. [Advisories](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51797309896) passed. The audited commit passed the same in run
[51793499116](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51793499116).

| Gate | Ubuntu 3.11 | Ubuntu 3.14 | Windows 3.11 | Windows 3.14 |
|---|---|---|---|---|
| Tests, lint, dependencies, P3-C, P5, XSS in browser, packaging | Passed | Passed | Passed | Passed |
| Report end to end, with the design checks | Passed | Passed | **Not run** | Passed |
| SQLite viewer over HTTP | Passed | Passed | **Not run** | **Not run** |
| Installation of the wheel with the install script | **Not run** | **Not run** | Passed | **Not run** |

"Not run" is by design of `tools/ci.py`, not a failure. CI does not check: coverage in percent, performance, screenshots, real cloud accounts, container images.

## Local tests and performance

- Local tests on the laptop are a selection. One of 137 failed and `test_characterization.py` could not be loaded, both because the local Python has no `pkg_resources`. Two JSON limit
  tests fail there because Windows refuses their long names. All of them pass in CI.
- Revision 1 measured performance once, with other work in parallel. Revision 2 repeated it three times alone:
  [figures](PCI-01-CURRENT-ARCHITECTURE.md#performance). The proportions were the same. It is still one computer, synthetic AWS data, seven services, no collection from APIs, and the
  viewer in the browser was not measured.
- The measuring and probe scripts were not committed. PCI-02 creates repeatable versions.

## Excluded paths

- Excluded: names such as `.env*`, `*.key`, `secrets.*`, and folders such as `build`. Two tracked files match: `docker/.env` and
  `ScoutSuite/providers/aws/resources/secretsmanager/secrets.py`. The second is ordinary source code with an unlucky name.
- Before revision 2 the rule was broken: early tool runs and one text search over `docker/` read them. Nothing except line counts was kept.
- Now the tools leave them out before Git compares anything, and refuse to read them. They appear in the inventory without lines; the changed one is P7 with unknown confidence.
- **Rule for every later tool:** use `unread()` from `tools/pci_provenance.py`, and never run a search that cannot be limited in this way.
