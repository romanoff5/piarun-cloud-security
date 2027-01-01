# 28 — Installed Azure artifact and package boundaries

Status: needs-triage
Isolated status: Azure-only prototype wheel and sdist verified. Clean installation, upgrade and rollback passed with installed offline smoke. Inactive source integration requires AWS-only artifact exclusion proof (2027-01-02 owner decision); final supported-distribution proof is blocked by tickets 48 and 49.
Phase: PCI-09A
Parent: [53](../../pci-01r/issues/53-azure-rules.md)
Blocked by: [04](04-sdk-api-foundation.md), [27](27-cli-report-compatibility.md)
Charter: [PCI programme charter](../../pci-programme/spec.md) and [phase spec](../spec.md).
Classification: Technically dependent on the listed child contracts. The owner assigned isolated packaging verification. Formal acceptance remains gated.

## Scope

In the isolated worktree, prepare an Azure profile prototype and validate wheel/metadata behavior. Reconcile proposed release packaging with ticket 48 after gate.

## Evidence and tests

Inventory artifacts, dependency tree and imported/runtime/data paths. Review licences and notices. Use identical clean environment inputs for AWS-only absence proof when ticket 48 artifact exists.

## Acceptance

Azure and compatibility install/upgrade/smoke runs succeed on claimed matrix. AWS-only wheel, sdist, image and reports exclude new Azure code and dependencies. Missing ticket 48 artifacts leave production package acceptance pending.

Apply [shared phase acceptance](../compatibility.md), scope limits and provenance rules. Before integration retain the compatibility route; record rollback for this slice and any limits in progress evidence.

## 2027-01-01 checkpoint

The existing [build metadata](../../../pyproject.toml) defines a single `ScoutSuite` distribution with both source trees, the legacy
CLI/report entry points and combined requirements. Two targeted cases in [test_packaging.py](../../../tests/test_packaging.py)
passed for requirement metadata and source package discovery. The local branch and tracked-artifact inventory found no ticket 48
outputs. A by-hand source package subset cannot prove the required published package boundary.
[Ticket 48](../../pci-01r/issues/48-two-distributions.md) must supply the actual distribution profiles for isolated
install, upgrade, rollback, license/notice inventory and absence checks.

## Installed Azure-only prototype evidence

The [runner](../../../tools/pci09a_azure_artifact.py) used committed source snapshots `266cc9af2` and `7f0c6d064`.
The [smoke](../../../tools/pci09a_azure_artifact_smoke.py) ran outside the checkout with a fresh Python 3.14.4 Windows AMD64
runtime. The pinned builder used build 1.3.0, setuptools 84.2.1, and wheel 0.48.0. The wheels came from a pre-acquired local
wheelhouse. Build and install used local inputs and no package index. The repository offline guard was active during each
installed smoke, including its DNS-block check. It was able to run the real assessment and reporting code with mocked Azure
transports, replay JSON-in-JavaScript and SQLite, and reapply a known report exception.

Both wheels match the 138 Azure/owned shared Python files of their selected snapshots. The runner verified selected
source distribution files byte-for-byte before building wheels from them. It allowed only expected generated metadata
and kept the product license and notices. A synthetic unexpected Python member was rejected by both prototype verifiers.
Installed checks confirmed Azure Identity imports and that ScoutSuite, AWS, GCP and Kubernetes packages or implementations
were absent. Install, upgrade and rollback passed `pip check` and installed smoke. The prior-report replay counts
were 0, 2 and 2. The independent reviewer passed the scoped prototype source checks. The unchanged product installation
was outside the experiment.

Run `python -B tools/pci09a_azure_artifact.py --wheelhouse <local-wheelhouse> --baseline 266cc9af2 --candidate 7f0c6d064`.
To pre-acquire the wheels, use `python -B -m pip --isolated download --only-binary=:all: --dest <local-wheelhouse> -c constraints/combined-py314.txt -r constraints/build-py314.txt aiohttp asyncio-throttle azure-core azure-identity yarl`.
The prototype commands exercise the Azure programmatic route. This proof leaves the production compatibility wheel, supported
CLI distribution, co-installation, other platform checks and artifact-level licence review pending.

| Prototype artifact | SHA-256 from the final local run |
| --- | --- |
| `piarun_azure_prototype-0.0.0.dev1+g266cc9af2244-py3-none-any.whl` | `15152a04cf9f480db6e766eb2a7bf67fc63aff5a91af8930cf07773f14fadd38` |
| `piarun_azure_prototype-0.0.0.dev1+g266cc9af2244.tar.gz` | `369a542b1eaa0a2b743cada407f10402c4b59c498c874b2825f4a6b6b8138d8f` |
| `piarun_azure_prototype-0.0.0.dev2+g7f0c6d064d4a-py3-none-any.whl` | `c2039da6f286dbf026b03ce07cef550875f1be6dca5dcfba8bb9b3a28082d92a` |
| `piarun_azure_prototype-0.0.0.dev2+g7f0c6d064d4a.tar.gz` | `9fdf42f390bf4b8b24dab92d4f608467efe65fb1795416ad83cf5ff63b4f48cb` |

The check was repeated on 2027-01-01 with the baseline `7f0c6d064` and the candidate `7b4552962`, which has the rule profiles and `origin/main` at
`10e2a9d1c`. Both builds, the installation, the upgrade, the rollback and the installed offline smoke passed; the candidate has 142 package files. The smoke
does not use a rule profile. Two builds of one revision give other checksums, so the checksums identify files of one run and do not prove a repeatable build.

### Installed dependency and notice inventory

The direct runtime dependencies are aiohttp, asyncio-throttle, azure-core, azure-identity and yarl.
These are installed distribution metadata and notice-file counts. pip is test-environment tooling.
Where no short declared licence was available in metadata, the included notice remains the authority for release review.

| Installed package | Declared licence or classifier | Notice files |
| --- | --- | ---: |
| `PyJWT 2.15.1` | MIT | 1 |
| `aiohappyeyeballs 2.7.1` | PSF-2.0 | 1 |
| `aiohttp 3.14.5` | Apache-2.0 AND MIT | 2 |
| `aiosignal 1.4.0` | Apache 2.0 | 1 |
| `asyncio-throttle 0.1.1` | MIT | 1 |
| `attrs 26.1.0` | MIT | 1 |
| `azure-core 1.41.0` | MIT | 1 |
| `azure-identity 1.27.1` | MIT | 1 |
| `certifi 2026.10.23` | MPL-2.0 | 1 |
| `cffi 2.1.1` | MIT-0 | 1 |
| `charset-normalizer 3.5.2` | MIT | 1 |
| `cryptography 50.0.2` | Apache-2.0 OR BSD-3-Clause | 3 |
| `frozenlist 1.8.0` | Apache-2.0 | 1 |
| `idna 3.20` | BSD-3-Clause | 1 |
| `msal 1.39.0` | MIT | 1 |
| `msal-extensions 1.3.1` | MIT License | 1 |
| `multidict 7.2.1` | Apache-2.0 | 1 |
| `piarun-azure-prototype 0.0.0.dev2+g7f0c6d064d4a` | GPL-2.0-only | 2 |
| `pip 26.0.1` | MIT | 22 |
| `propcache 0.5.4` | Apache-2.0 | 2 |
| `pycparser 3.12` | BSD-3-Clause | 1 |
| `requests 2.34.2` | Apache-2.0 | 2 |
| `typing_extensions 4.16.0` | PSF-2.0 | 1 |
| `urllib3 2.8.0` | MIT | 1 |
| `yarl 1.25.1` | Apache-2.0 | 2 |

### Remaining production gates

Ticket [48](../../pci-01r/issues/48-two-distributions.md) still needs viewer tickets 42/43 feeding 46 and exports/history
ticket 45 feeding 47. Ticket 41's frame switch is on main. From the approved ticket 48 distributions, verify installed
compatibility and co-installation, supported platform upgrade and rollback, licences and notices, and the final entry points.
Ticket [49](../../pci-01r/issues/49-aws-gate.md) must independently establish AWS-only wheel, sdist, image and report absence
evidence and planted inherited-asset detection; it remains mandatory for AWS-only acceptance, production activation and
supported-distribution inclusion (and may run on a clean `main` commit containing inactive source once exclusion is proven).
Under the 2027-01-02 owner decision, inactive source integration into `main` separately requires pre-merge proof that Azure
source, SDKs (including transitive dependencies), assets, plugins, entry points and registration are excluded from AWS-only
artifacts. Formal artifact acceptance also needs cross-provider CI, remaining historical and profile dispositions, and the
staged integration and activation approvals in the [checklist](30-integrate-opt-in.md#integration-checklist).

## 2027-01-02 source-integration audit

- **Runtime isolation (clean):** zero references from `ScoutSuite/__main__.py`, `ScoutSuite/core/`, `ScoutSuite/providers/base/`, `ScoutSuite/report_tools.py`, or non-Azure `piarun/` to `piarun.*.azure` or `ScoutSuite.bridge.azure_*`. `constraints/aws-core-py314.txt` contains zero Azure-exclusive SDKs (only shared `asyncio-throttle`, `typing-extensions`, `urllib3`).
- **Artifact isolation (BLOCKED):** `pyproject.toml` (`include = ["ScoutSuite*", "piarun*"]`, `dependencies = {file = ["requirements.txt"]}`), `MANIFEST.in` (`recursive-include piarun *.py`, `recursive-include ScoutSuite *.py`), `docker/Dockerfile-base` (copies whole trees and installs `constraints/combined-py311.txt`), and `docker/Dockerfile-aws` (`FROM scoutsuite-fork-base:local`) include all Azure modules and SDKs; `tests/test_packaging.py` and `tools/verify_distribution.py` enforce full-tree shipping. Local `build`/`wheel` packages are absent in `C:\Python314\python.exe`, and Docker daemon (`dockerDesktopLinuxEngine`) is not running.
- Full audit matrix, dependency/licence inventory and ticket-58 handoff: [source-integration-readiness.md](../source-integration-readiness.md).
