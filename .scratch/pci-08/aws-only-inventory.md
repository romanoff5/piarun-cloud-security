# T48-01 — Inventory of `piarun` runtime imports, assets & AWS-only closure

Status: **done** (2027-01-02, commit recorded in [MODERNIZATION_PROGRESS.md](../../MODERNIZATION_PROGRESS.md)).
Task: [T48-01](issues/01-inventory-boundaries.md) · Spec: [pci-08/spec.md](spec.md) · Parent: [ticket 48](../pci-01r/issues/48-two-distributions.md)
Baseline inspected: `main` at `d28ce0fd8da5c61b891ad6db8de503c3e809876e` (= `origin/main` at inspection time).
Method: ephemeral AST scan of all tracked `piarun/**/*.py` (499 files), read-only inspection of `constraints/`, `requirements*.txt`, `pyproject.toml`, `MANIFEST.in`, `piarun/report/viewer/**`, `piarun/report/resource_types/**`, `piarun/rules/data/**`, `tools/ci.py`, `tools/pci_boundaries.py`. No file outside this document and the ticket/progress records was changed. Scan scripts were ephemeral (`/tmp`), not committed.

## 1. Third-party imports in `piarun/`

AST scan (`ast.Import`/`ast.ImportFrom`, absolute only; stdlib and internal `piarun.*` imports excluded). Split by subpackage: `piarun/providers/aws/**` vs everything else.

### Shared (non-AWS) `piarun/` — exactly one third-party import

| Package | Importing file | Line | Full module |
| --- | --- | --- | --- |
| `asyncio_throttle` | `piarun/providers/run_context.py` | 16 | `asyncio_throttle` |

No other subpackage (`contracts`, `engine`, `model`, `report`, `rules`, `providers` outside `aws/`) imports any third-party package. The report HTTP server uses stdlib `http.server` only.

### AWS `piarun/providers/aws/**` — three third-party packages

| Package | Import sites | Files | Full modules |
| --- | --- | --- | --- |
| `boto3` | 2 | `sign_in.py:6`, `region_list.py:2` | `boto3`, `boto3.session` |
| `botocore` | 34 | `preflight.py:11-12`, `clients.py:6`, `gaps.py:7`, `pages.py:5`, and 29 `facade/*.py` files | `botocore`, `botocore.exceptions`, `botocore.config` |
| `dateutil` | 1 | `resources/acm/certificate_fields.py:3` | `dateutil.parser` (`python-dateutil` package) |

No dynamic imports (`__import__`, `importlib.import_module`, `import_module`, `exec`, `eval`) exist anywhere in `piarun/` — verified by AST scan and by `tools/pci_boundaries.py`, which checks the same names. No SDK import appears outside `piarun/providers/aws/` (also enforced by `pci_boundaries.py`: only `piarun.providers` may import an SDK).

### Positive control — traced to licence metadata (installed distributions, Python 3.14.4)

| Distribution | Version | Licence |
| --- | --- | --- |
| `boto3` | 1.43.123 | Apache-2.0 |
| `botocore` | 1.43.123 | Apache-2.0 |
| `s3transfer` | 0.19.3 | Apache-2.0 |
| `jmespath` | 1.1.0 | MIT |
| `six` | 1.17.0 | MIT |
| `urllib3` | 2.8.0 | MIT |
| `asyncio-throttle` | 0.1.1 | MIT |
| `python-dateutil` | 2.9.0.post0 (pinned for ≥3.14; 2.8.0 installed in the dev environment) | Dual License: BSD-3-Clause **or** Apache-2.0 (the installed metadata records "Dual License" without naming either; the upstream project records both alternatives — no legal clearance claimed) |

Licences match spec section 5, `L-04`: the AWS closure is Apache-2.0/MIT plus the BSD-3-Clause alternative of `python-dateutil`; no `aiohttp`/`yarl` (Apache-2.0 Azure deps) and no `certifi` (MPL-2.0) import exists in `piarun/`.

### Negative control — forbidden tokens

Zero import statements in `piarun/` contain `ScoutSuite`, `azure`, `google`, `kubernetes`, `aiohttp` or `yarl` (case-insensitive; scan exits 0 on zero hits, non-zero on any hit). `includes.zip` is never referenced by any `piarun/` file (Python or asset). The inherited `ScoutSuite` package is imported only by `ScoutSuite/bridge/`, enforced by `tools/pci_boundaries.py`.

## 2. Data assets inside `piarun/`

529 tracked non-`.py` files; extensions only `.json` (473), `.js` (39), `.css` (15), `.ico` (1), `.html` (1). No `.zip`, `.txt`, `.pem` or binary blobs other than the icon.

| Path | Count | Content | AWS-only? |
| --- | --- | --- | --- |
| `piarun/providers/aws/catalogue/` | 54 json | service catalogue (53 services + `common.json`) | yes |
| `piarun/providers/aws/rules/` | 364 json | ruleset definitions (7), findings (335), conditions (11), filters (5), catalogs (6) | yes |
| `piarun/report/resource_types/aws/` | 53 json | resource page declarations | yes (AWS subfolder only; no other provider folder exists) |
| `piarun/report/security_report/schema-v1.json` | 1 json | report-integration JSON Schema | shared |
| `piarun/report/viewer/` | 1 html, 39 js, 15 css, 1 ico | report viewer shell | shared |
| `piarun/rules/data/aws-actions.json` | 1 json | AWS action/resource table for rules | yes |

All assets are AWS-specific or shared viewer/schema data. Zero non-AWS provider asset trees exist in `piarun/` (no `azure/`, `gcp/`, `kubernetes/`, `aliyun/`, `oci/`, `digitalocean/` folders).

### Viewer external references

`piarun/report/viewer/page.html` references only local assets (`inc-piarun/favicon.ico`, local CSS/JS). The only external URLs in the viewer are the attribution links in `about.js` (repository and upstream GitHub pages, plain `<a href>` links — no CDN, no `fetch`, no external stylesheet/script). Zero CDN references.

## 3. Legacy couplings inside `piarun/` (not imports)

These are string/path constants that preserve historical report compatibility (PCI-12 requires keeping them); they do not import or load inherited code:

| Kind | Locations |
| --- | --- |
| Historical report format markers (`scoutsuite_results =`, `scoutsuite-results/`, `scoutsuite_results_*` filenames, schema IDs `scoutsuite-findings-comparison-v1`, `scoutsuite-finding-row-v1`, `scoutsuiteFinding/v1`–`v2`, `scoutsuite-semantic-facts`, `scoutsuite-evidence-snapshot`) | `contracts/javascript.py:15`, `report/compare.py:10`, `report/findings.py:8`, `report/finding_exports.py:61`, `report/history.py:11`, `report/http_files.py:13-14`, `report/scan_files.py:19,44,48,52`, `report/http_server.py:159`, viewer `js/results.js:24`, `js/scan_history.js:161-178`, `js/settings.js:53` |
| `inc-scoutsuite/licenses` — licence text folder beside a report, written by the inherited `ScoutSuite/output/html.py` pipeline | `report/page.py:19`, viewer `js/about.js:8` |
| `inc-fontawesome/css/all.min.css` — bundled icon font, extracted by the inherited pipeline from `ScoutSuite/output/data/includes.zip` | `report/page.py:20` |
| `SCOUTSUITE_BACKUP_RPO_MINUTES` environment variable name | `providers/aws/facade/operational_evidence.py:221` |
| Comments/docstrings naming ScoutSuite | `providers/aws/facade/listing.py:9`, `providers/aws/preflight.py:50`, `providers/run_context.py:44`, viewer `css/tokens.css:5` |

Consequence for the AWS-only artifact: the viewer itself is self-contained (`inc-piarun/`), but a rendered report page additionally references `inc-scoutsuite/licenses/` and `inc-fontawesome/css/all.min.css`, which today come from the inherited `ScoutSuite/output/data/` assets (`includes.zip`, 25 entries: `inc-bootstrap/`, `inc-fontawesome/`, `inc-handlebars/`, `inc-jquery/`, `inc-scoutsuite/`). T48-03/T48-05 must decide whether the AWS-only distribution ships those two folders independently (licence texts are mandatory notices; the icon font is OFL-1.1) or the report page degrades gracefully without them. Recorded as an unresolved question (Q-1), not changed here.

## 4. Dependency boundary — `constraints/aws-core-py314.*` vs the `piarun` closure

`constraints/aws-core-py314.txt` / `.lock` pin 38 packages (CPython 3.14, Windows/Linux). The transitive closure that `piarun` actually imports, verified on 2027-01-02 against the `Requires-Dist` metadata of the locally installed distributions (boto3 1.43.123, botocore 1.43.123, s3transfer 0.19.3) with `importlib.metadata`, no network:

```
asyncio-throttle==0.1.1          (direct runtime, shared)
boto3==1.43.123                  (direct runtime, AWS)
  ├─ botocore==1.43.123          (transitive, also imported directly by piarun)
  │    ├─ jmespath==1.1.0        (transitive)
  │    ├─ python-dateutil==2.9.0.post0  (transitive; piarun also imports dateutil.parser directly)
  │    │    └─ six==1.17.0       (transitive)
  │    ├─ s3transfer==0.19.3     (transitive; depends back on botocore)
  │    └─ urllib3==2.8.0         (transitive)
  └─ jmespath==1.1.0             (transitive)
```

Counts per platform (extras excluded; `botocore[crt]`/`awscrt` is an optional extra, not part of the default closure):

- **Linux:** 8 runtime packages — `asyncio-throttle`, `boto3`, `botocore`, `jmespath`, `python-dateutil`, `s3transfer`, `six`, `urllib3`.
- **Windows:** the same 8. Verified against installed metadata: no package in the closure declares `colorama` or `pyreadline3`, with or without a win32 marker. The earlier claim that they were "botocore conditional" requirements was wrong.
- **Build-only:** `setuptools==84.2.1` (also `pyproject.toml` `build-system.requires`) — not a runtime import.

The lock's `colorama==0.4.6; sys_platform=="win32"` and `pyreadline3==3.5.6; sys_platform=="win32"` entries belong to the shared-core/inherited side, not to the AWS closure. Their real consumers in the lock are: `colorama` ← `typer`, `coloredlogs`, `pygments` (win32 extras); `pyreadline3` ← `humanfriendly`. They are therefore in the exclusion list below, not in the closure.

Closure diff (`aws-core-py314.lock` minus the 8-package closure): 30 packages, all belonging to the shared-core/inherited side, none imported by `piarun`:
`annotated-doc`, `backports-tarfile`, `cheroot`, `cherrypy`, `cherrypy-cors`, `colorama`, `coloredlogs`, `httpagentparser`, `humanfriendly`, `jaraco-collections`, `jaraco-context`, `jaraco-functools`, `jaraco-text`, `markdown-it-py`, `mdurl`, `more-itertools`, `netaddr`, `policyuniverse`, `portend`, `pygments`, `pyreadline3`, `rich`, `setuptools`, `shellingham`, `sqlitedict`, `tempora`, `typer`, `typer-slim`, `typing-extensions`, `zc-lockfile`.

Notes:

- `requirements-core.txt` claims `policyuniverse` is imported by "the shared condition engine"; no `piarun/` file imports it (only inherited `ScoutSuite/` does). The AWS-only constraint file can therefore drop all 30 extras; T48-06 decides the trimmed file.
- `setuptools==84.2.1` in the lock is the build backend pin (also in `pyproject.toml` `build-system.requires`), not a runtime import.
- Consumer today: `tools/ci.py` installs the whole `aws-core-py314.lock` into the `aws` CI profile and `requirements-core.txt` against `aws-core-py314.txt` into the `core` profile. A trimmed AWS-only file must keep the `--require-hashes` install path working (T48-06/T48-08).
- No `azure-*`, `msal*`, `msgraph*`, `google-*`, `grpcio`, `kubernetes`, `aliyun-*`, `oci`, `pydo`, `cherrypy*`, `coloredlogs`, `netaddr`, `policyuniverse`, `sqlitedict`, `aiohttp` or `yarl` appears in any `piarun/` import — the spec's condition ("unless T48-01 proves a direct `piarun` import") is satisfied: none is proven.
- Unresolved for T48-06: whether `urllib3` extras (`brotli`, `h2`, `pysocks`) are wanted; the default closure needs none of them.

## 5. Package inputs, entry points and registration (current `main`)

- `pyproject.toml`: `name = "ScoutSuite"`, dynamic version from `ScoutSuite.__version__`, dependencies from `requirements.txt` (49 packages, all providers), scripts `scout`/`scout-report` into `ScoutSuite`, `include = ["ScoutSuite*", "piarun*"]`. No `piarun` entry point or provider registration exists yet — ticket 47 owns that.
- `MANIFEST.in`: `recursive-include ScoutSuite` and `recursive-include piarun`, plus constraints, docs, tools, docker. Nothing AWS-specific yet; T48-03 specifies the allowlist.
- Provider registration inside `piarun/`: only the AWS catalogue (`piarun/providers/aws/catalogue/`); no factory registers Azure/GCP/K8s/Aliyun/OCI/DO. The inherited registration lives in `ScoutSuite/core/cli_parser.py`.
- Historical readers: `piarun/contracts/` (schema 0/1 JS/JSON/SQLite) — self-contained, verified import-free in section 1. T48-04 verifies reading without `ScoutSuite` installed.

## 6. Acceptance checks executed

| Check | Command | Result |
| --- | --- | --- |
| Import boundaries | `python -B tools/pci_boundaries.py` | `Import boundaries: 0 problems`, exit 0 |
| AST import scan (shared/AWS split) | ephemeral script, this document §1 | 1 shared + 3 AWS packages; forbidden-token hits: 0 |
| Forbidden-token scan | same script | exit 0 (zero `ScoutSuite`/`azure`/`google`/`kubernetes`/`aiohttp`/`yarl` imports) |
| Closure diff | ephemeral script, §4 | 8-package closure fully present in lock; 30 extras identified (corrected 2027-01-02: `colorama`/`pyreadline3` are not botocore requirements — see §4) |
| Whitespace | `git diff --check` | exit 0 |
| Environment | — | CPython 3.14.4, pip 26.2.2; installed closure versions match §1 table |

## 7. Unresolved questions (recorded, not guessed)

- **Q-1:** AWS-only rendered reports reference `inc-scoutsuite/licenses/` (mandatory notices) and `inc-fontawesome/css/all.min.css` (OFL-1.1 icon font), today supplied by the inherited asset pipeline from `includes.zip`. Decide in T48-03/T48-05 whether the distribution ships these two folders independently or the page degrades without them.
- **Q-2:** `requirements-core.txt` still claims the shared condition engine imports `policyuniverse`; `piarun/` does not. Whether the shared-core requirements file itself is trimmed belongs to T48-06, not here.
- **Q-3:** The dev environment has `python-dateutil==2.8.0` while the ≥3.14 pin is `2.9.0.post0`; offline tests here ran against the older one. The lock pins the correct version; no action needed beyond noting it.

## 8. Readiness of the following tasks

- **T48-02** (artifact verifier): ready — the exact excluded-path list, forbidden token set and positive-control requirements are now evidenced.
- **T48-03** (allowlist spec): ready — package-data allowlist confirmed by §2; Q-1 must be resolved inside it.
- **T48-04** (historical reader isolation): ready — §1 proves `piarun/contracts/` imports nothing third-party except via shared stdlib; verification run is mechanical.
- **T48-05** (container/installer spec): ready — §4 gives the exact trimmed closure; Q-1 affects the viewer asset copy step.