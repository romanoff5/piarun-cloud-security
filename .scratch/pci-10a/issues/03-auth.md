# PCI-10A.03 — SDK and authentication

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.02](02-coverage.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). This slice implements independently specified authentication and provenance.

## Scope

Implement explicit cluster/context selection and approved authentication using official Python SDK; isolate credentials and TLS.

## Out of scope

Unrelated providers, inherited implementation reuse, live assessments, remediation, unapproved shared changes and default switching (except the explicitly approved switch in PCI-10A.16).

## Implementation requirements

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and [execution plan](../execution-plan.md). Keep changes within the assigned slice.

## Acceptance criteria and required tests

- Mock valid and invalid context, expired credentials and TLS failure.
- reject implicit credential discovery and unapproved executable plugins.
- no credentials in logs.

## Definition of done

Record changed files, source/version references, provenance, test commands and results, residual gaps, commit SHA and next eligible ticket. Preserve all existing gates and tests; no unapproved integration or switch. Mark done only with evidence.

## Accepted interface

[`open_session`](../../../piarun/providers/kubernetes/session.py) takes an explicit `ClusterTarget` and authorized kubeconfig bytes or
explicit `Credentials`. The target supplies a stable cluster account ID, context name and expected HTTPS origin. A selected context
must resolve to exactly one named cluster and user and match that origin. The kubeconfig current-context, context namespace and lookup
defaults have no effect on cluster identity or later scan selection. Direct credentials bind to the operator's target without a file
lookup. The session returns the shared `Place` account and bounds an adapter's SDK operation, including its response read, with the
given concurrency and timeout. Entry performs no API request. This is the lifecycle boundary for ticket 04.

The supported mechanisms are an explicit static bearer token or an unencrypted client certificate and private key with an explicit CA
bundle. Kubeconfig fields carry the CA and certificate pair inline. An explicitly supplied expiry is checked at setup and before calls.
For opaque credentials without declared expiry, the server remains the authority. Rejected authentication responses are classified
without SDK error text. File references inside kubeconfig, exec plugins, auth providers, automatic refresh, ambient or in-cluster
discovery, proxy use, hostname overrides and TLS bypass are excluded from this slice. Cloud-managed authentication stays in its later
review. [Kubeconfig v1](https://kubernetes.io/docs/reference/config-api/kubeconfig.v1/),
[kubeconfig trust](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/),
[Kubernetes authentication](https://kubernetes.io/docs/reference/access-authn-authz/authentication/).

The pinned async SDK could otherwise use environment proxies or `.netrc` credentials. A redirect could send a request to an unintended
endpoint. Each client owns a verified TLS configuration and a read-only request boundary at the approved origin, disables environment
trust and rejects redirects and replacement authorization before further requests. Client-key files required by OpenSSL exist only
inside a private temporary directory during synchronous client construction. The adapter removes them before the session is yielded
and refuses the SDK initialization path when TLS key logging is enabled. Run the SDK on a trusted host with private local temporary
storage. Abrupt process termination during construction is outside the cleanup guarantee. A host replacement at the same trusted
origin is outside proof of the operator's cluster identity. [Tagged SDK transport](https://github.com/kubernetes-client/python/blob/v37.0.3/kubernetes/aio/client/rest.py),
[aiohttp middleware](https://docs.aiohttp.org/en/stable/client_advanced.html#client-middleware),
[Python TLS configuration](https://docs.python.org/3.14/library/ssl.html#ssl.create_default_context).

## Acceptance evidence

| Criterion | Result |
|---|---|
| Mock valid and invalid context, expired credentials and TLS failure. | Passed. Synthetic token and certificate cases cover explicit and duplicate contexts, origin mismatch, malformed input, declared expiry, SDK authentication denial, and hostname/certificate failures. |
| Reject implicit credential discovery and unapproved executable plugins. | Passed. Rejected configuration never constructs an SDK client. The real SDK transport was tested offline for environment isolation, origin/method enforcement and redirect rejection. |
| No credentials in logs. | Passed. Error messages contain fixed diagnostics and discard raw SDK error chains. Synthetic canaries were absent from messages and captured logs. |
| Runtime lifecycle, offline isolation and provenance. | Passed. Parallel instances, stream-compatible limits, cancellation, timeout, key cleanup and idempotent close exercised. Scoped ratchet, import boundary and provenance checks passed. |

Started from `18044491b08f7d3e23e219dbb64decac73659996`. Implementation commit `9c07db5bbf74a08ef09a47ccd1d84a109f9640b7`.
[Progress](../progress.md#2026-12-29--pci-10a03) records 217 passing tests, the isolated SDK environment, provenance and deferred gates.
[PCI-10A.04](04-discovery.md) is the next eligible isolated ticket. Managed-cluster runtime compatibility, SDK distribution and legacy
integration remain later acceptance work.
