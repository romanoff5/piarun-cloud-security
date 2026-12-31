# Foundation SDK and baseline evidence

[Programme charter](../pci-programme/spec.md) · [SDK decision ticket](issues/04-sdk-api-foundation.md) ·
[Foundation requirements](foundation-requirements.md)

## Azure Public dependency and API decision

The isolated foundation uses the repo's pinned `azure-identity 1.27.1`, `azure-core 1.41.0`, `msal 1.39.0`,
`msal-extensions 1.3.1` and `aiohttp 3.14.5` for explicitly selected async credentials. Ticket 62's Identity security fix is
preserved. The foundation chooses injected read-only ARM REST for subscription Get and List at version `2022-12-01`.
The resource SDK is only a compatibility boundary here. Future tenant collection uses stable Graph v1.0 where a verified
endpoint and permission manifest exist. Neither Graph enumeration nor management-group collection is part of the foundation.
No project dependency, shared constraint, packaging or installed scanner changes are needed for this slice.

Verification ran on Windows Python 3.14.4 in a fresh Azure-only venv. Wheels came from the local cache, with SHA-256 checked
against the cached public index entries. The isolated runtime and test dependencies for this check included
`azure-mgmt-resource 15.0.0`, `azure-mgmt-sql 4.0.0`, `six 1.17.0`, `asyncio-throttle 0.1.1`,
`yarl 1.25.1`, `pytest 9.2.0`, `pytest-cov 7.1.0`, `coverage 7.17.0` and `mccabe 0.7.0`.
Used `pip --isolated install --no-index --no-deps --find-links` with the repo's constraints. `pip --isolated check` passed.
Public SDK signatures verified async CLI, client-secret and managed-identity token and close methods. Real Azure Resource and
SQL client constructors with fail-on-request transports and fail-on-token credentials exposed the expected subscription and
SQL operation groups. No SDK token request, CLI invocation, metadata access or transport request was made by the probe.

The cached wheel metadata declares MIT for Azure Identity, Azure Core, MSAL, MSAL Extensions and asyncio-throttle, Apache-2.0
for yarl, and Apache-2.0 AND MIT for aiohttp. The existing notices remain in place. Artifact-specific notice and advisory
review still applies before packaging.

- Azure Identity exposes a synchronous `DeviceCodeCredential` but no async equivalent in this release. Device-code and password
  remain available on the compatibility route; an isolated caller receives an explicit failure for unsupported modes, with no
  implicit substitution. Expanding device support needs a cancellable verified design. Password deprecation and the fallback
  duration remain owner decisions.
- The pinned managed-identity class can select workload identity or an alternate endpoint from ambient environment settings.
  The isolated scope is explicit Azure Public VM managed identity with named subscription reads, no tenant-wide enumeration and
  no workload/endpoint fallback. Unsupported host variants stay on the compatibility route. No auth cache,
  SDK body, token, or credentials are persisted in evidence.
- The pinned async CLI credential can call its synchronous equivalent under a Windows loop without subprocess support.
  The isolated SDK factory refuses that runtime before invocation and passes the expected tenant on every admitted CLI token request.
- The resource SDK imports `six` in a fresh install even though `pip check` did not detect the missing import. Resolve it from
  the repo's `six 1.17.0` pin when exercising the legacy Resource SDK. The independent subscription REST boundary does not
  depend on the legacy management package.
- Reproduced Azure Public SDK compatibility only. Service-specific SDKs, additional clouds, Graph consent/availability,
  and separately packaged Azure installations have their respective later gates. The existing pinned requirements, SDK
  publishing links and E-56 advisory evidence are recorded in [permissions](permissions.md).

## Unchanged baseline blocker

Reproduced in a separate clean detached worktree at
`e8628361d18d695f79fffd79279198f7bb246c51`, using the existing Windows Python 3.14.4 environment, without installing or
modifying any package there. Commands used `python -B -m pytest -q -p no:cacheprovider --tb=short`.

| Baseline target | Outcome | Cause |
| --- | --- | --- |
| `tests/test_m11_sdk_compatibility.py` | Blocked at collection, exit 2, 1 error | `google.cloud.kms_v1.gapic.key_management_service_client` imports `pkg_resources`, raising `ModuleNotFoundError: No module named 'pkg_resources'`. |
| `tests/contract/test_schema.py` | 2 passed, 2 failed, 8 setup errors, exit 1 | GCP report cases use the same obsolete import. AWS and Azure direct format cases passed; the GCP-backed layout/sample/damage cases did not. |

Installed baseline `google-cloud-kms 1.3.0` differs from the repo's combined pin `3.17.0`; baseline `setuptools 84.2.1`
does not provide that import. This reproduces the failure independently of Azure foundation work. No shared dependency,
GCP source, or existing environment change was made. A separately authorized compatible combined environment is needed for
overall cross-provider validation.

## `pkg_resources` restored (2026-12-31)

The owner installed `setuptools 80.9.0` from the pip cache in the user packages of `C:/Python314/python.exe` (3.14.4). All 511 hashed files match
the wheel (SHA-256 `062d34222ad13e0cc312a4c02d73f059e86a4acbfbdea8f8f76b28c99f306922`). `google.cloud.kms_v1` imports and `pip check` passes.
No repository dependency, pin, code or gate changed. Runs are on `c6f41782b`, with the command above.

| Target | Outcome |
| --- | --- |
| `tests/contract/test_schema.py` | 12 passed. The blocker is gone. |
| Account and field mapping, harness, report contract, characterization, catalogues, gaps, earlier-provider values, rulesets, M07 | All passed |
| `tests/test_m11_sdk_compatibility.py` alone | Still stops at collection, now with `collections.Callable` in `httplib2shim 0.0.3`. This is the pinned version. The import needs the bootstrap of the command line first, see [tests/README.md](../../tests/README.md). |
| The same after a module that loads the bootstrap | 3 passed, 3 failed |

The three failures come from installed SDKs that are older than the pins: `google-cloud-kms` 1.3.0 for 3.17.0, `google-cloud-monitoring` 1.1.0 for
2.31.0 and `azure-mgmt-sql` 1.0.0 for 4.0.0. They are not failures of the code under test, and M11 stays unverified on this computer.

This is a workaround for the old KMS SDK, with a [follow-up for Google Cloud](gcp-dependency-follow-up.md). The repository pins `setuptools 84.2.1`, also for builds, so package work such as
[ticket 28](issues/28-package-boundaries.md) needs an environment with the pins.
