# Follow-up for the owner: dependencies of Google Cloud (PCI-09B)

[Programme charter](../pci-programme/spec.md) · [Environment evidence](foundation-environment.md) · [Ticket 54](../pci-01r/issues/54-gcp-foundation.md)

Date: 2026-12-31. Status: for the owner to move into ticket 54. PCI-09B has no specification of its own: it is tickets 54 to 57 of the
[PCI roadmap](../pci-01r/spec.md). They are shared documents, and `ticket-50` may change only Azure-owned ones. So the requirement stands here.
Nothing was modernised, installed or pinned for it.

## Cause

`setuptools 84.2.1` has no `pkg_resources` any more. Two packages that are installed on the owner's computer import it:

| Installed package | Import | Pin of this repository |
| --- | --- | --- |
| `google-cloud-kms 1.3.0` | `google/cloud/kms_v1/gapic/key_management_service_client.py`, lines 20 and 48 | 3.17.0 |
| `google-cloud-monitoring 1.1.0` | six `google/cloud/monitoring_v3/gapic/*_service_client.py` | 2.31.0 |

The chain for KMS, reproduced offline with the import blocked:

```text
ScoutSuite/providers/gcp/facade/kms.py:1                     from google.cloud import kms_v1
google/cloud/kms_v1/__init__.py:24                           from google.cloud.kms_v1.gapic import key_management_service_client
google/cloud/kms_v1/gapic/key_management_service_client.py:20  import pkg_resources
ModuleNotFoundError: No module named 'pkg_resources'
```

**The pins are not the cause.** M11 already moved both packages to 3.17.0 and 2.31.0, and the constraints pin `setuptools 84.2.1` beside them. The computer
still has versions from before M11, also `google-api-core 1.34.1` for the pin 2.43.2, `protobuf 3.20.3` for 6.33.5 and `grpc-google-iam-v1 0.12.7` for
0.14.6. An environment with the pins should therefore not need the import. That was not checked here, because no such environment exists on this computer.

What remains old in the pins themselves:

- `httplib2shim 0.0.3` uses `collections.Callable`, which Python 3.10 removed. It works only after the bootstrap of the command line.
- `oauth2client 4.1.3` and `httplib2shim` are [no longer maintained](../../docs/pci/PCI-01/PCI-01-DEPENDENCY-MAP.md).

## Temporary workaround

`setuptools 80.9.0` is in the user packages of `C:/Python314/python.exe` (3.14.4). It is below 84.1.0, which fixes CVE-2026-59890 and GHSA-xmj3-9gf7-h52w
([improvement plan](../../docs/modernization/IMPROVEMENT_PLAN_2026-12.md)).

- **Risk:** the computer has a version with a known vulnerability. Packages that are built or installed with it are exposed.
- **Limit:** it stays in this one test environment. It must not enter a pin, a constraint, a build, an image or CI, and nothing is released from it.
- **End:** ticket 54 ends it. An environment with the present pins, which needs a separate approval, could end it sooner.

## Requirement for ticket 54

To add under "Scope", as mandatory:

> - **Current dependencies.** Use stable Google Cloud SDK versions that Google supports at that time, chosen from its documentation and advisories.
> - Nothing that the Google Cloud adapter imports, directly or through another package, uses `pkg_resources` or another removed interface. Replace
>   `httplib2shim` and `oauth2client`, or state for each why it must stay and until when.
> - The adapter works with the `setuptools` version that the repository pins and with the supported release at that time. No downgrade is needed.

To add under "Acceptance":

> - In a clean environment with Python 3.14 and only the pins, `pip check` passes, and every module of the adapter imports with `pkg_resources` blocked and
>   without the bootstrap of the command line.
> - The advisory check of all constraint sets has no open entry for these packages, or an accepted one with an end date.
> - `tests/test_m11_sdk_compatibility.py`, the schema and mapping contracts and the offline Google Cloud tests pass there. Results of AWS and Azure stay equal.
> - The computer's `setuptools 80.9.0` is replaced by the pinned version, and the environment evidence says so.

The existing gates for security, architecture, provenance and acceptance stay as they are. Ticket 54 is blocked by [ticket 49](../pci-01r/issues/49-aws-gate.md).
