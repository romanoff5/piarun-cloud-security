# PCI-08 / Ticket 48 — Single Independent Distribution Architecture

Date: 2027-01-02. Status: **planning complete; implementation not started** (documentation only).
Parent: [ticket 48](../pci-01r/issues/48-two-distributions.md). Charter: [PCI programme charter](../pci-programme/spec.md).
Inputs: [ticket 46](../pci-01r/issues/46-large-reports.md), [ticket 47](../pci-01r/issues/47-scan-application.md), [ticket 49](../pci-01r/issues/49-aws-gate.md), [PCI-01 licence assessment](../../docs/pci/PCI-01/PCI-01-LICENCE-ASSESSMENT.md), and Azure readiness on `origin/ticket-50` (`.scratch/pci-09a/source-integration-readiness.md`, commit `fe247953a`).

## 1. Current packaging blockers (inherited & multi-provider coupling)

| Surface | Current state on `main` (`6fa6506cf`) | Why it blocks an independent AWS-only distribution |
| --- | --- | --- |
| `pyproject.toml` | `name = "ScoutSuite"`, `dependencies = {file = ["requirements.txt"]}` (49 packages), `include = ["ScoutSuite*", "piarun*"]`, scripts `scout = "ScoutSuite.__main__:run_from_cli"`, `scout-report = "ScoutSuite.report_tools:main"` | Ships inherited `ScoutSuite`, future inactive provider packages, and all 49 multi-cloud SDKs (Azure, GCP, Aliyun, OCI, K8s, DO) |
| `MANIFEST.in` | `recursive-include ScoutSuite ...`, `recursive-include piarun ...` | Includes inherited runtime and any inactive `piarun/*/azure/` or `piarun/*/kubernetes/` trees in the sdist |
| `requirements.txt` / `constraints/combined-*.txt` | Combined multi-cloud closure including `azure-identity`, 12 `azure-mgmt-*`, `msgraph-core`, GCP, Aliyun, OCI, `kubernetes`, `pydo` | Couples AWS-only builds to non-AWS SDKs and legacy `pkg_resources` / `python-dateutil<2.8.1` constraints |
| `docker/Dockerfile-base`, `Dockerfile-aws`, `bin/container-install-scoutsuite.sh` | Python 3.11 base copies whole `ScoutSuite` + `piarun`, installs `constraints/combined-py311.txt`; `Dockerfile-aws` builds `FROM scoutsuite-fork-base:local` | Wrong Python minor (3.11 vs 3.14), ships whole trees and multi-cloud SDKs |
| `scripts/install-fork.ps1`, `select-scanner.ps1`, `invoke-selected-scout.ps1` | Hard-code distribution `ScoutSuite`, version `5.14.0+romanoff5.main`, `constraints\combined-py314.txt`, `scout.exe` | Installer builds and verifies the combined package, not an AWS-only distribution |
| `tools/ci.py` & `tools/verify_distribution.py` | `build` builds combined `ScoutSuite`; `verify_distribution.py` requires `check_files(source, 'ScoutSuite')`, `dist.requires == requirements.txt`, CLI help listing `aws`/`azure`/`gcp` | Gate enforces full-tree combined packaging until cutover |
| `tests/test_packaging.py` | Asserts `len(active) == 49`, `ScoutSuite` scripts, and 100% of `piarun/` + `ScoutSuite/` discovered | Protects current combined builds; must migrate only with ticket 48 cutover |
| Legacy runtime (`ScoutSuite/`) | `__main__.py`, `core/cli_parser.py` (registers Azure/GCP/K8s/Aliyun/OCI/DO), `providers/base/`, `output/html.py`, `output/data/includes.zip`, `report_tools.py`, `bridge/*` | Replaced functionally by ticket 47; remains until PCI-11 retirement |

Positive baseline already verified on `main`: `piarun/` contains **zero** imports from `ScoutSuite/`. Outside `piarun/providers/aws/`, the only non-stdlib import in `piarun/` is `asyncio_throttle`. Inside `piarun/providers/aws/`, the only non-stdlib imports are `boto3` and `botocore`.

## 2. Target architecture (single independent AWS-only distribution)

- **One installable distribution**, initially AWS-only. No compatibility distribution.
- **Package root allowlist:** `piarun` only, explicitly excluding inactive providers until their own activation gates pass.
  - Included: `piarun`, `piarun/model`, `piarun/engine`, `piarun/contracts`, `piarun/providers`, `piarun/providers/aws/**`, `piarun/rules` (AWS/shared data only), `piarun/scan` (once ticket 47 adds AWS scan orchestration), `piarun/report` (shared viewer, exports, HTTP server, historical readers, `resource_types/aws/**`).
  - Excluded from AWS-only wheel, sdist, and container image: `ScoutSuite/**`, `piarun/*/azure/**`, `piarun/*/kubernetes/**`, `piarun/*/gcp/**`, `piarun/*/aliyun/**`, `piarun/*/oci/**`, `piarun/*/digitalocean/**`, `ScoutSuite/bridge/**`, `.reference/**`, `docs/**` (except mandatory notices/metadata), `tests/**` (wheel & image; decide sdist inclusion explicitly in T48-03), `docker/.env`, caches, and build outputs.
- **Package-data allowlist:** `piarun/providers/aws/**/*.json`, `piarun/report/resource_types/aws/*.json`, `piarun/report/viewer/{favicon.ico,page.html,css/*.css,js/*.js}`, `piarun/rules/data/**`. Mandatory legal files via `license-files`: `LICENSE`, `NOTICE.md`, `CHANGES.md`, `licenses/*.txt`.
- **Dependency boundary:** dedicated AWS-only runtime requirement file + hash-locked Python 3.14 constraints derived from `constraints/aws-core-py314.lock` trimmed to what `piarun` actually imports (`asyncio-throttle`, `boto3`, `botocore`, and their transitive closure: `jmespath`, `python-dateutil`, `s3transfer`, `six`, `urllib3` — exact closure verified in T48-01). No `azure-*`, `aiohttp`, `yarl`, `msal*`, `msgraph*`, `google-*`, `grpcio`, `kubernetes`, `aliyun-*`, `oci`, `pydo`, `cherrypy*`, `coloredlogs`, `netaddr`, `policyuniverse`, or `sqlitedict` unless T48-01 proves a direct `piarun` import.
- **Entry points & CLI:** ticket 47 defines the independent `piarun` CLI entry point and AWS-only provider registry. Compatibility alias decision (whether to keep a `scout` console script pointing into `piarun` or adopt a new primary command) is an open owner decision recorded below (OD-48-1).
- **Historical report compatibility:** handled entirely by independent `piarun/contracts/` (schema 0/1 JS/JSON/SQLite readers from tickets 40, 44, 45) and `piarun/report/viewer/` (tickets 41–43, 46). Zero `ScoutSuite` modules or `includes.zip` assets required in the distributed artifact.

## 3. Coexistence of inactive Azure and Kubernetes source

Under owner decision `10fe17c068f86aa734cd6cb42aa3940967eb1c23` (2027-01-02), inactive Azure (`ticket-50`) and Kubernetes (`ticket-58`) source may coexist in Git without entering AWS-only artifacts:

1. Build profiles use **explicit allowlists** (`piarun/providers/aws/**`, etc.), never wildcards like `piarun*` + denylist alone (denylist guards are secondary defence-in-depth).
2. `pyproject.toml` / `MANIFEST.in` / `.dockerignore` / `tools/verify_aws_artifact.py` all verify the same shared allowlist contract so wheel, sdist, and container image stay aligned.
3. Inactive provider subpackages (`piarun/*/azure/**`, `piarun/*/kubernetes/**`) and migration bridges (`ScoutSuite/bridge/azure_*`, etc.) are never registered in the AWS-only provider factory or entry points. Unsupported-provider CLI requests fail before authentication, SDK construction, or network access.
4. `tools/verify_aws_artifact.py` (T48-02) fails closed if any excluded path, metadata requirement, entry point, plugin, or dynamic import appears in an artifact, and proves detection using synthetic planted files (`azure`, `kubernetes`, inherited `ScoutSuite`, `.reference/`).
5. `ticket-50` and `ticket-58` each add their provider-specific dependencies only outside `constraints/aws-core-py314.*` until their activation gate (post-ticket-49).

## 4. Compatibility with tickets 46–49, PCI-09A, PCI-10A, PCI-11, PCI-12

- **Tickets 46 & 47:** T48-01 through T48-05 run now (read-only analysis, standalone verifier, specs, historical reader check). T48-06 through T48-10 wait for ticket 46 (final report asset/limit decisions) and ticket 47 (independent CLI, AWS-only registry, exit codes, cleanup).
- **Ticket 49 (AWS independence gate):** consumes the built AWS-only wheel, sdist, container image, manifests, SBOM, planted-file positive controls, and clean-install synthetic scan from T48-10.
- **PCI-09A (`ticket-50`) & PCI-10A (`ticket-58`):** unblock their AWS-only artifact-exclusion requirement once T48-02 + T48-06–08 deliver verified exclusion; licence (`L-04`) and independent review gates remain separate.
- **PCI-11 (legacy retirement):** consumes the tracked migration-only inventory of `ScoutSuite/**`, `constraints/combined-*.txt`, legacy Dockerfiles, and `tools/` bridges produced in T48-10. No inherited code is deleted in ticket 48.
- **PCI-12 (final independence & Zero Upstream References):** receives clean-install manifests, positive controls, notice inventory, and metadata reference findings from T48-10. No history rewrite or notice removal in ticket 48.

## 5. Unresolved licensing and architecture decisions

| ID | Topic | Status | Impact / owner action |
| --- | --- | --- | --- |
| `L-04` | `GPL-2.0-only` repo with `Apache-2.0` packages (`boto3`/`botocore` in AWS; `aiohttp`/`yarl` in Azure; `kubernetes==37.0.3` in K8s) and `MPL-2.0` (`certifi`) | **OPEN (legal)** | Blocks publishing container images and formal licensing clearance of source integration/distribution. Do not change licences or remove notices. |
| `L-03` | Whether delivered HTML reports require the full licence text alongside the notice | **OPEN (legal)** | Full text is already bundled as precaution; retain until counsel confirms. |
| `L-06`–`L-08`, `L-11` | Format/ID rights, AI-assisted provenance, local-code separability, rule-set selection | **OPEN (PCI-12)** | Retain provenance ledger and notices; does not block T48-01–05. |
| `OD-48-1` | Target distribution name, version scheme, and console script names (`piarun` vs `scout` alias) | **OPEN (owner)** | Needed before T48-06 cutover. Preserve compatibility contract documented in ticket 47. |
| `OD-48-2` | Sdist contents: ship `tests/` in sdist or omit for minimal distribution? | **OPEN (owner)** | Needed before T48-06; wheel and image always exclude `tests/`. |
| `OD-48-3` | Transition period: keep a separate combined CI lane for legacy `ScoutSuite` until PCI-11, or replace `tools/ci.py build`? | **OPEN (owner)** | Needed before T48-08 so legacy tests stay verifiable without shipping combined artifacts. |
| `OD-48-4` | Local Docker daemon & build tooling (`build`, `wheel`) availability for image verification | **Environment blocker** | Needed to execute T48-07 locally (otherwise run in CI once defined). |

## 6. Assumptions and constraints

- Python 3.14 is the only tested runtime (`requires-python` stays `>=3.11` until the owner raises it, with no syntax beyond 3.11).
- No inherited files are deleted during ticket 48; retirement happens in PCI-11.
- Preserve the 200-line architecture ratchet for all new handwritten source/scripts/tests.
- No global package installation, no full local test suite, no live cloud/cluster calls, no artifact publishing.
