# PCI-10A.26 — Assess load balancers that nobody registered

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: S.
Dependencies: [PCI-10A.09](09-network.md). The owner approved the decision below on 2026-12-30.
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-11 (Medium).
Rechecked on `4502d9ac7`.

## Problem

NET-07 needs an entry in the profile for each single Service. Without one, `source_ranges` in
[network_services.py](../../../piarun/rules/kubernetes/network_services.py) returns unknown. In the audit a new LoadBalancer Service that allows
`0.0.0.0/0` was unknown. The control works only for Services that somebody has already reviewed. NET-01 shows the exposure, but not the open
range.

## Owner decision

Approved on 2026-12-30: this order of decisions.

| Policy for the Service | Declared ranges | Result |
|---|---|---|
| Entry for this Service and class | Any or none | As today |
| No entry, but a default for its load balancer class | Any or none | Compared with the default |
| Neither | Contains `0.0.0.0/0` or `::/0` | **Flagged** (today: unknown) |
| Neither | Other ranges, or none | Unknown, as today |

Missing ranges without any policy stay unknown, because their effect depends on the load balancer controller. The third row changes the
[coverage row](../coverage-v1.md#network-exposure-and-isolation), which now makes a missing policy unknown.

## Scope

- Add default ranges per load balancer class to the service policy. The class "not set" is a class of its own.
- An entry for a Service takes precedence over the default. Two matching entries or two defaults for one class are an invalid profile.
- Show in the evidence whether an entry, a default or no policy was used.
- Revise the coverage row.

## Out of scope

Provider annotations, internal load balancers, firewall state and reachability.

## Acceptance criteria and required tests

- All rows of the table are tested, with IPv4 and IPv6.
- An entry overrides a stricter and a looser default.
- A default of one class does not apply to another class or to a Service without a class.
- An unlisted Service with one open and one narrow range is flagged and names the open range.
- An invalid range beside an open one leaves the Service flagged and the coverage incomplete.

## Compatibility and rollback

Some results change from unknown to a decision. Rule ID and permissions do not change. Revert the commit to roll back.

## Definition of done

Follow [PCI-10A](../spec.md), [AGENTS.md](../../../AGENTS.md) and the [execution plan](../execution-plan.md). Work offline with synthetic data.
Do not reuse inherited implementation, add permissions or integrate into `main`. Record changed files, sources, provenance, test commands and
results, residual gaps and the commit SHA. Mark done only with evidence.

## Acceptance evidence

NET-07 distinguishes exact Service policy, class default and no policy. It flags an observed unrestricted IPv4 or IPv6 range without
registration and keeps a malformed sibling range visible as incomplete coverage. Missing ranges without policy stay unknown. Two policy
entries for one scope are rejected. The guarded network, version and compatibility selection passed 82 cases, including six new cases.
Architecture passed. The [coverage row](../coverage-v1.md#network-exposure-and-isolation) and network ledgers record this policy change.
