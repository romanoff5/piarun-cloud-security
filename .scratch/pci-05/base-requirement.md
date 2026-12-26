# What the new AWS base has to do

Requirement for [ticket 22](../pci-01r/issues/22-provider-runtime.md), written on 2026-12-26. Its author has read the inherited base. Whoever writes the code
**has not read it** and works from this page, the tests and the documentation of Python and the SDK ([rules of the phase](spec.md#rules-for-this-phase)).

**Do not open:** `ScoutSuite/providers/utils.py`, `ScoutSuite/providers/base/resources/base.py`, and in `ScoutSuite/providers/aws` the files `utils.py`, `facade/utils.py`,
`facade/basefacade.py`, `resources/base.py`, `resources/regions.py`. The same holds for their history. Open their users only if a test cannot be understood without it.

## Names

156 own files use these names, so names and parameters stay. `tests/contract/test_aws_base.py` and `test_aws_base_tree.py` say what each does; the number is how often AWS modules use it.

| Name | Uses | In short |
|---|---:|---|
| `get_non_provider_id(name)` | 66 | `scoutid-` and the SHA-1 of the name in UTF-8. **It never changes**: exceptions of customers contain it. It is no protection, only an identifier |
| `run_concurrently(function)` | 165 | One blocking request in a thread of the run, within its limits, once. Context variables are visible in the thread |
| `map_concurrently(coroutine, items, **same)` | 23 | Results in the order of the items. A failed item is a gap and is left out |
| `get_and_set_concurrently(coroutines, items, **same)` | 26 | Every coroutine for every item. A failure is a gap and stops nothing else |
| `AWSFacadeUtils.get_client(service, session, region=None)` | 152 | One client for each run, session, service and Region; `None` and a gap if it cannot be made |
| `AWSFacadeUtils.get_all_pages(service, region, session, operation, key, **parameters)` | 52 | One list from every page |
| `AWSFacadeUtils.get_multiple_entities_from_all_pages(…, keys, **parameters)` | 1 | The same for several keys: `{key: list}` |
| `AWSFacadeUtils.record_listing_failure(service, error, operation, region=None)` | 76 | The gap of a failure that the caller caught |
| `AWSFacadeUtils.record_incomplete(service, items, operation, region=None)` | 7 | The gap of a service that uses an incomplete list of another one |
| `IncompleteList` | 18 | A `list` that says: not everything was read |
| `DENIED_CODES` | 1 | The codes of a refused request, see below |
| `AWSBaseFacade(session=None)` | 44 | Keeps `session` |
| `AWSResources(facade)` | 86 | A `dict` with `facade` and an async `fetch_all` |
| `AWSCompositeResources(facade)` | 11 | The same, with `_children`: pairs of class and name |
| `Regions(service, facade)` | 49 | A composite for every Region that `facade.build_region_list` names |

`facade/listings.py` and `facade/s3_policies.py` are own code of ticket 105 and only change their import.

Not needed: retries of `run_concurrently`, since the SDK repeats throttled requests, and `secret_patterns`, which only EC2 user data uses (ticket 26).

## Rules

- **No failure is silent.** Each one is a gap with service, Region, operation and reason. Reasons hold codes only, no message of the SDK: it can contain names of the customer.
- **Cancellation is not a failure.** It ends all work of the call and leaves no gap.
- **Bounded:** never more requests at once than the run allows, and no task for each of thousands of items.
- **Order:** results and Regions do not depend on which answer came first.
- **Telemetry:** the final answer of every request is counted by service, Region, operation and outcome. An expected absence is no failure: `s3:GetPublicAccessBlock` with `NoSuchPublicAccessBlockConfiguration`,
  `s3:GetBucketEncryption` with `ServerSideEncryptionConfigurationNotFoundError`, `backup:GetBackupVaultAccessPolicy` with `ResourceNotFoundException`. Parameters and contents are never kept.
- **Denied** are `AccessDenied`, `AccessDeniedException`, `UnauthorizedOperation`, `AuthorizationError`, `AccessDeniedFault`; **unsupported** are `UnsupportedOperation`, `UnknownOperationException`, `InvalidAction`.
- **An unread list also leaves a message**, not only a gap. The run turns a message of a service without a gap of its own into one. If `elbv2` asks for a list of `ec2`, the gap belongs to `ec2`; without the message `elbv2` would look complete.
- **Outcomes:** HTTP 401 and 403 are denied whatever the code is. An answer with an error code is never a success, even with status 200. Counting never raises, since that would break the request.
- A `None` that the parent holds under the name of a child counts as absent.
- **X-17 stays for now:** a refused second page loses the first. Its repair is a commit of its own, with the list of changed findings (decision B).

## Place

- Code: `piarun/providers/aws/`, in modules by responsibility: identifiers, concurrency, clients and pages, gaps, resources. It imports nothing from `ScoutSuite`.
- The run (limits, threads, gaps, clients) is `piarun/providers/run_context.py`. That is own code; it moved there from `ScoutSuite/core`, where the old import path still works.
- `piarun` cannot call the console of ScoutSuite. The base has one place for messages, `report_failure(message)`: it logs with `logging.getLogger('scout')`, level error, and appends to `errors` of the active run
  a dictionary with `service` (value of `current_service`), `file` and `line` of the exception that is handled, `exception` (the message as text), `traceback` (text) and `additional_details` (`None`).
  This list stays on the computer of the user, so the message may name the resource.
- AWS modules get the new base through `ScoutSuite/bridge/aws_base.py` until ticket 24 moves them. In this ticket only their imports change. The old base stays for the frozen providers.

## Done when

- The new base is in `BASES` of `tests/contract/test_aws_base.py`, and all tests pass for both.
- [Records of collection](../pci-01r/issues/104-collection-reference.md) of all 27 services and `tests/data/default-output.json` are equal, with no new record. Not more requests, not slower.
- All tests that patch the old path patch the new one, without a changed expectation.
- The ratchet, the boundaries and the ledger pass. The ledger entry says that the author has not read the inherited files.
