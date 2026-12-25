# PCI-01 Dependency map

Revision 2, 2026-12-25, under the [programme charter](../../../.scratch/pci-programme/spec.md). Figures: [reconciliation](PCI-01R-RECONCILIATION.md).

## Dependencies on Scout Suite, by kind

| Kind | Present? | Where | End state |
|---|---|---|---|
| Inherited source | Yes, 58,107 production lines | [Inventory](PCI-01-PROVENANCE-INVENTORY.csv), mainly P1-P3 | Replaced, phases PCI-04 to PCI-10D |
| Runtime: does the program call or download upstream? | No | - | - |
| Build: does packaging use upstream? | No | - | - |
| Tests | 1,611 inherited lines; 152 test files import `ScoutSuite` modules and 89 patch objects | `tests/` | Contract tests first (PCI-02); old tests go after proof of equal coverage |
| Data formats | Results schema, item paths, rule format, exception files, report file names | [Contracts](PCI-01-CURRENT-ARCHITECTURE.md#life-of-a-scan) | External contracts, kept stable. The new code has its own internal model and writes the same formats |
| Names | `ScoutSuite` package, `scout` commands, `scoutsuite-*` files, CSS and script names | [NOTICE.md](../../../NOTICE.md) | New names for package and files; `scout` commands and old file names stay readable. The package is removed in PCI-11 |
| Required attribution | LICENSE, NOTICE, README, report footer, package authors | [NOTICE.md](../../../NOTICE.md) | Stays while a release contains inherited code |

## Internal modules that hold the system together

| Module | Used by | Why it matters |
|---|---:|---|
| `providers/utils.py` | 202 modules | Name hashing, throttling and thread helpers. 61 local modules need it |
| `core/console.py` | 108 | Logging and error list |
| `aws/resources/base.py` | 98 | Base class of AWS resources |
| `aws/facade/base.py` | 92 | Creates every AWS facade |
| `core/run_context.py` (local) | 71 | Limits, errors, collection gaps |

**Consequence:** a small independent runtime (helpers, facade base, resource base, region handling) must come first. It lets most local AWS code
move without inherited imports.

## Third-party packages

Versions are those of the last verified build (Python 3.11, 136 packages with all providers, including the scanner). The AWS-only constraint file has 38.

| Packages | Used in | Needed? | Isolation and replacement |
|---|---|---|---|
| boto3, botocore | 33 AWS modules; DigitalOcean storage | Yes | Keep behind facades. Exceptions of botocore are also used outside of them |
| policyuniverse | `core/conditions.py` only; also uses a private function of it | Partly | A shared module needs it for AWS policies only. Move it to AWS; an own action matcher needs the published AWS action list and tests |
| cherrypy, cherrypy-cors | `core/server.py`; the second is not imported | First: only for the SQLite viewer | Python's `http.server` could replace it if the loopback, origin and size checks are tested again. Remove the second |
| sqlitedict | Encoder and server | Only for SQLite reports | Python's `sqlite3` with JSON values; old files still need the safe reader |
| netaddr, python-dateutil, coloredlogs, asyncio-throttle | Conditions, encoder, logging, rate limit | Small uses | Standard library, together with the module that uses them |
| 13 azure-* packages, msgraph-core | Azure | While Azure is supported | Old versions, frozen by the deferral. One advisory is accepted until 2027-03-31 |
| google-*, grpcio, oauth2client, httplib2shim | GCP; Kubernetes for authentication | While GCP is supported | oauth2client and httplib2shim are no longer maintained; replace in PCI-09B |
| aliyun-*, oss2, oci, pydo, kubernetes | One provider each | Owner's decision, PCI-10A to PCI-10D | Installed for everybody today; optional extras would remove most packages for AWS users |
| Bootstrap, Bootswatch, Handlebars, jQuery, Font Awesome | Report | While the viewer uses them | Hashes and licenses are recorded in `tools/report_assets.json` |

Licenses of these packages: [licence assessment](PCI-01-LICENCE-ASSESSMENT.md).

A replaced package needs tests for its contract, the offline import test of all providers, the advisory check and a new lock for each profile.
