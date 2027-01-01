# PCI-10A.32 — Filter object lists inside the scanner

Status: done
Parent: [Ticket 58](../../pci-01r/issues/58-kubernetes-evaluation.md). Size: M.
Dependencies: [PCI-10A.05](05-rbac.md), [PCI-10A.06](06-collection.md), [PCI-10A.27](27-request-retry.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). Source: independent audit of `ffa7d4527`, finding K8S-01 (High).

## Problem

The adapter needs a `ProjectedListReader` that removes values which a scan must not keep. Only tests had one. A real scan gave the server version and
otherwise `ProjectionUnavailable`.

## Decision of the owner (2027-01-01)

The filter runs **inside the scanner**. Nothing is installed in the cluster. This changes one rule of [PCI-10A.06](06-collection.md) and of the
[permissions matrix](../permissions-v1.md#data-boundary-and-forbidden-access): a list may reach the memory of the scanner before it is filtered. What the
scanner keeps, assesses, logs and reports stays limited to the approved fields. The 24 grants do not change, and Secret objects stay out of reach.

## Requirements

1. The list route opens only for a second client that the filter owns. An operation through `session.call` or `session.read` still cannot fetch a list.
2. That client reads the approved collections only, with the same origin, TLS, token, redirect, header and retry rules. It cannot read discovery paths.
3. The filter copies the fields that [resource_fields.py](../../../piarun/providers/kubernetes/resource_fields.py) names, and drops everything else. A field
   that a later Kubernetes version adds is dropped too.
4. Derived fields, and nothing else about their source:

   | Field | From |
   |---|---|
   | `image` | Registry, repository and digest of the reference, split as [reference v0.6.0](https://github.com/distribution/reference/blob/v0.6.0/normalize.go) does. Not the tag |
   | `secretReferences` | `env[].valueFrom.secretKeyRef`, `envFrom[].secretRef`, `secret` and `projected` volumes: names and keys |
   | `hostOverrides` | A host that is not empty in a probe or a lifecycle hook: which hook and field, not the host |
   | `seLinuxOptions` | The type, and whether user, role and level are set |
   | `sourceType` | The name of the one volume source. None, or more than one, leaves it out, so the result is unknown |
   | `serviceAccountTokens` | The declared audience, word for word as `audienceClass`, and the duration |
   | `ownerReference` | The one reference with `controller: true` |
   | `defaultClass`, `storageClassName` | The annotations that Kubernetes itself reads for them, and no other annotation |
   | `matchConditionsPresent` | Whether there are match conditions, not their text |

5. All labels of Pods and Namespaces are kept, with the coverage `all`. Which keys a selector needs is not known before the policies are read, and `AGENTS.md`
   asks to keep tags.
6. A list that is not valid, has another API version or is larger than 64 MiB is a gap. An invalid object is a gap and never stops the others.
7. No error, log or representation contains a value from a list.

## Known limit

For a live Pod the API does not show who added a token volume: the author, or the ServiceAccount admission. The name of a volume is no proof. So KSPM-ID-06 is
unknown for such Pods. It decides for the templates of controllers.

A profile that approves a token projection names the audience exactly as the workload declares it. Without a declared audience, which means the API server,
an approval cannot match and the result is unknown. The audience is an identifier and not a secret, so it is kept and not replaced by a label.

## Out of scope

Command line, registration, report format, other fields, new grants, live clusters, integration into `main`.

## Acceptance criteria and required tests

- Synthetic lists in the shape of the real API, for all 21 resources, go through the session, the filter and the 47 rules.
- Marked values in every place where Kubernetes lets a user write free text never appear in the inventory, the findings or an error.
- `session.call` still cannot fetch a list; the client of the filter cannot fetch Secrets, subresources, other scopes or discovery.
- Paging, retries, denied lists, invalid lists, invalid objects and lists above the limit keep their meaning.
- A removal of the filter step makes the marked-value test fail. Record that check.

## Compatibility and rollback

A caller asks for the filter explicitly: `KubernetesProvider(session, reader=session.filtered_lists())`. Without a reader the gap `ProjectionUnavailable` stays.
Revert the commit to roll back.

## Acceptance evidence

- [48 tests](../../../tests/test_pci_10a_list_filter.py) of the filter and [20 tests](../../../tests/test_pci_10a_list_reader.py) from the session to the 47 rules,
  with [raw lists](../../../tests/pci_10a_raw_lists.py) for all 21 resources. Every rule gets items, no service has a gap, and no marked value is in
  the inventory or the findings.
- Counter-check: without the step that selects the fields, 35 of the first 65 tests fail.
- With the real SDK 37.0.3 the filter reaches the connector for a list. `session.call` does not, and the client of the filter does not for nine other paths.
- Cost: 6,000 Pods in 24 pages of 1.2 MiB take 1.6 s on the owner's computer. One page needs 8 MiB of Python memory at most.
- The guarded selection passes with 1,291 tests: the 1,223 from before without a change, and these 68. Provenance:
  [filter](../../../docs/pci/ledger/pci10a-kubernetes-list-filter.json), [tests](../../../docs/pci/ledger/pci10a-kubernetes-list-filter-tests.json).
- Independent review is pending and belongs to [PCI-10A.15](15-review.md).
