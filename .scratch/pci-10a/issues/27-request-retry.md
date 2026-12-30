# PCI-10A.27 — Retry transient failures of every approved request

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.03](03-auth.md), [PCI-10A.04](04-discovery.md), [PCI-10A.06](06-collection.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-12 (Medium).
Rechecked on `4502d9ac7`.

## Problem

The [specification](../spec.md#architecture-and-collection) asks for retry and backoff. Only list pages are retried, and only after throttling
or a timeout. Discovery and `/version` get one attempt. The `Retry-After` header is ignored. All unmapped HTTP errors and connection failures
share the code `request_failed`, so a temporary 503 cannot be told from a permanent 400.

| One failure in the audit | Effect |
|---|---|
| 429 on `/apis` | 14 resource types unavailable |
| Timeout on `/api` | 7 gaps |
| 429 on `/version` | Version unknown, reported as `VersionReadFailed` |
| `request_failed` on a Pod list | All Pods of the namespace missing |

The gaps are reported correctly, but one short disturbance can make a scan of a busy cluster almost useless.

## Scope

- Use one retry policy for `/version`, discovery and list pages. It retries throttling, timeouts, HTTP 500, 502, 503 and 504, and failed
  connections.
- Give temporary server and connection failures their own fixed session codes. Keep `request_failed` for the rest.
- At most three attempts per request, as for lists today. Use exponential backoff with jitter.
- Respect `Retry-After` in seconds up to a documented maximum. If the server asks for more, stop and report the gap. Pass on only the validated
  number, never header text.
- Wait outside the session limit, so that a waiting request does not block others. Check credential expiry before every attempt.
- Limit the total waiting time of a scan, so that a cluster that is down fails quickly.
- Report distinct reasons for a throttled and a timed-out `/version`.

## Out of scope

Expired snapshots and continuation tokens, credential refresh, and retry inside a projector.

## Acceptance criteria and required tests

- One 429, 503, timeout and connection failure, followed by success, leaves no gap. This is tested for `/version`, for aggregated and
  unaggregated discovery, and for the first and a later list page.
- Three failures give one gap with the right reason and exactly three requests.
- 400, 401, 403, 404, 410, a refused redirect and a TLS failure are not retried.
- `Retry-After` is tested with a valid value, zero, a value above the maximum, a negative value, a date and text.
- Cancellation during a wait ends at once and closes the session. Expired credentials stop the retry.
- A retried list page neither duplicates nor loses an item.
- Tests use a controlled clock and controlled jitter. They do not sleep.

## Compatibility and rollback

New gap reasons appear. Requests, paths and permissions do not change. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

Each approved read gets at most three adapter attempts. Jitter ranges from 125–250 ms before attempt two and 250–500 ms before
attempt three. A valid delta-seconds header can raise the delay up to five seconds. A larger value stops the retry. Invalid or date
values leave the jittered delay in force. The session reserves at most ten seconds of total backoff across concurrent requests.
Read slots are released during backoff, and closure cancels waits. The per-request timeout and credential checks still apply to every attempt.

The guarded metadata, collection, authorization and SDK selection passed 204 tests, including 40 new cases. Architecture passed.
The bounded policy preserves paginated snapshots and distinct gap reasons, and adds no permitted operation or dependency.
[API conventions](https://kubernetes.io/docs/reference/using-api/api-concepts/).

Combined acceptance found that aiohttp 3.14.5 could replay particular connection failures inside each adapter attempt. Two real-SDK
regressions with a mocked connector initially counted six attempts. The transport now translates those errors before aiohttp's replay
handler, so the shared policy makes exactly three connector attempts. The backoff budget covers the replays as well.
