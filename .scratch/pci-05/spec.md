# PCI-05 — Provider runtime and AWS adapter

Date: 2026-12-26. Status: **done on 2026-12-29 and accepted by the owner (E-67)**, see the [acceptance](#acceptance-of-the-phase). Approved on 2026-12-26 with all three recommendations (E-50).
Charter: [PCI programme charter](../pci-programme/spec.md). Roadmap: [PCI-05](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-05-provider-runtime-and-aws-adapter---effort-xl).

## First rule: own code is not written a second time

Owner, E-47 and again for this phase on 2026-12-26. Most of the AWS collection is already our own work. This phase replaces **only what is left of Scout Suite**. Counted at `4d25f185f`
with the method of `tools/pci_inherited_lines.py`; lines that also stand in the upstream revision, an indicator and no proof:

| Files of PCI-05 | Files | Lines | From Scout Suite | What happens |
|---|---:|---:|---:|---|
| Own: the path does not exist upstream | 156 | 16,652 | 272 | **Moved, not rewritten.** Only imports and the path change. Their tests stay |
| Mixed: Scout Suite files with our changes | 140 | 11,435 | 6,378 | Our part moves to own files; only the rest is replaced |
| Nearly unchanged (90% or more) | 5 | 536 | 525 | Replaced |
| Upstream path without an inherited line | 33 | 33 | 0 | Moved or dropped |

93 of the 155 own Python files import inherited modules, nearly always the same few names: `AWSResources`, `AWSFacadeUtils`, `get_non_provider_id`, `Regions`, `run_concurrently`, `AWSBaseFacade`,
`AWSFacade` and `map_concurrently`. So the new base **keeps these names and their signatures**. An own module then needs new import lines and nothing else.

A ticket that finds more work in an own module than that stops and says so. A fault in own code gets its own ticket.

## Goal

AWS is collected, joined and described without inherited code. Resources, identifiers, field names, gaps, options, exit codes and permissions stay. No new service and no new permission.
A missing resource looks like a clean account, so "the same inventory" is the main acceptance of every ticket.

## Stages

| Stage | Tickets | Can be verified alone by | Way back |
|---|---|---|---|
| A. Reference | [104](../pci-01r/issues/104-collection-reference.md) | The record of today's collection; it fails for a lost resource, gap or request | Tests only |
| B. Base | [22](../pci-01r/issues/22-provider-runtime.md), [23](../pci-01r/issues/23-aws-authentication.md) | Same names, same results of the present tests; every credential source mocked | Revert one ticket |
| C. Own modules move | [24](../pci-01r/issues/24-move-local-aws-modules.md) | Diff shows imports and paths only; record unchanged | Revert one batch |
| D. Rest of the collectors | [25](../pci-01r/issues/25-aws-collectors-iam-kms.md), [26](../pci-01r/issues/26-aws-collectors-network.md), [27](../pci-01r/issues/27-aws-collectors-storage-databases.md), [28](../pci-01r/issues/28-aws-collectors-logging.md), [29](../pci-01r/issues/29-aws-collectors-messaging-compute.md) | Record unchanged, one service for each commit | Revert one service |
| E. Joining services | [30](../pci-01r/issues/30-aws-preprocessing.md) | Record and attack path data unchanged; each step with missing input | Revert one step |
| F. Catalogue and end | [31](../pci-01r/issues/31-aws-catalogue-switch.md) | Policy did not grow; full CI | Revert |

```mermaid
flowchart LR
    T104[104 reference] --> T22[22 base]
    T22 --> T23[23 authentication]
    T22 --> T24[24 own modules move]
    T22 --> D[25 to 29 rest of the collectors]
    T23 --> D
    D --> T30[30 joining services] --> T31[31 catalogue and end]
    T24 --> T31
```

## Inherited lines

| Ticket | Files with an upstream path | Lines there | From Scout Suite |
|---|---:|---:|---:|
| 22 base of the AWS modules | 6 | 693 | 354 |
| 22 base that all providers share | 10 | 1,309 | 859, see decision A |
| 23 authentication | 3 | 106 | 80 |
| 24 own modules | 156 own files | 16,652 | 272 |
| 25 IAM, KMS | 14 | 1,334 | 590 |
| 26 network services | 44 | 1,942 | 1,128 |
| 26 lists of protocols, ICMP types and address ranges (`ScoutSuite/data`) | 4 | 424 | 424 |
| 27 storage and databases | 37 | 1,889 | 1,003 |
| 28 logging and configuration | 22 | 1,002 | 440 |
| 29 messaging, compute, certificates | 31 | 1,062 | 496 |
| 30 joining services (`provider.py`) | 1 | 981 | 767 |
| 31 service list and `metadata.json` | 2 | 1,251 | 757 |
| Package files | 4 | 11 | 5 |
| **Together** | | | **7,175** |

The largest pieces of real work are `provider.py`, `metadata.json` and the network services, not the number of services.

## Decisions of the owner

| ID | Question | Accepted on 2026-12-26 |
|---|---|---|
| A | Ten files are the base of **all** providers (859 inherited lines). The six other providers are frozen and need them. What happens to them? | AWS gets its own base. The old files stay unchanged for the other providers, and their lines are counted for PCI-11 as a named adjustment, as in decision A of PCI-04. They can go when the last provider no longer needs them |
| B | Three known faults are in code that this phase replaces: [X-04](../../docs/pci/PCI-02/DISAGREEMENTS.md) (policies attached to nothing are never collected, so their rule always looks clean), X-07 (a network ACL looks closed after any "deny") and X-17 (a refused second page loses the first). Copy or repair? | Repair, each in its own commit after the replacement, with a list of changed findings. X-04 and X-07 can bring **new findings** in customer reports. None needs a new permission |
| C | There are no releases. How long does the old collector of a service stay? | Not beyond its ticket. After equal records it is deleted in the same ticket; the way back is a revert. No option and no second collector to maintain |

## Rules for this phase

- **Two steps for a mixed file.** First our part moves to an own file, and a short requirement is written: the fields that rules, evidence and report use, the operations, and the gaps. Then the rest is
  written from this requirement and the AWS API reference, in a session that has not read the inherited file. The planning session has read inherited code and does not write that part.
- **Record before change.** For every service: canonical inventory, gaps, requests by operation, and permissions, from synthetic answers with two pages, a refusal, throttling and missing fields.
- **A difference** is repaired, or it is listed with reason and source and approved by the owner. A missing resource without approval stops the phase.
- **Same number of requests** or fewer. More requests cost time and throttling in customer accounts.
- **Limits** of the [architecture ratchet](../../docs/architecture-ratchet.md) and dependency directions of [decision record 1](../../docs/adr/0001-separate-package-with-a-bridge.md) without an exception.
  An own module that is too long today keeps its recorded size when it moves; it is not split only for that.
- **Offline only.** A scan of a real test account needs separate approval, with account, operations, Regions and cost limit.

## Speed

Measured by ticket 104 with a fixed delay of 50 ms for each request ([budgets](../../docs/pci/PCI-02/BUDGETS.md#collection-of-aws)): 703 requests in 9.4 s. Up to 10 run at once, but only 3.7 on average; 3.5 s would be possible. Acceptance is "not slower, not more requests". A faster order of requests is welcome where the record stays equal, but no goal that could cost resources.

## Not in scope

New services, permissions, rules or texts; other levels; Azure, Google Cloud and the other providers; a new results schema; changes of own modules beyond imports and path.

## Risks

| Risk | Measure |
|---|---|
| A resource disappears without a message and the account looks cleaner | Stage A first; a deliberately lost resource, gap and page must make the record fail |
| Synthetic answers lack a form that AWS sends | Answers are checked against the service models of the SDK; forms named in tests of past faults are included |
| Own code is written anew by accident | The diff of ticket 24 is checked by a tool: imports and paths only |
| Hidden order between services in `provider.py` | Each step declares its inputs; a missing input is a gap |
| The shared base changes for frozen providers | Their files are not touched; import tests of all providers run |

## Acceptance of the phase

State on 2026-12-29, after [ticket 31](../pci-01r/issues/31-aws-catalogue-switch.md). A box is ticked only if it is met.

- [x] No AWS module imports inherited code. Inherited lines of PCI-05 are 0 after decision A.
  Nothing in `piarun` imports `ScoutSuite`, and the CI checks it. The last **33 lines are not replaced**, 24 of them names and signatures of the four files that connect AWS with the shared base ([list](../pci-01r/issues/31-aws-catalogue-switch.md#inherited-lines)).
  The owner counts them for PCI-11 with that base (E-66).
- [x] Inventory, identifiers, gaps and requests are as recorded in ticket 104, or the difference is approved. Differences: tickets [105](../pci-01r/issues/105-collection-repairs.md) and [106](../pci-01r/issues/106-aws-correctness-repairs.md#changed-findings), and those that tickets 22 to 31 name.
- [x] Own modules differ in imports and path only, or a ticket names the reason. Ticket 106 names what it changed.
- [x] The read-only policy did not grow. Options, exit codes and messages of authentication are the same, and no credential reaches logs or results. In the whole phase the policy got two list actions of IAM that ticket 25 names, because the collectors already called them.
- [x] Collection is not slower and sends no more requests than in the record: [807 requests in 8.5 s](../../docs/pci/PCI-02/BUDGETS.md#collection-of-aws), before 810 in 10.7 s. The very first record had 703, without the second pages that ticket 105 reads.
- [x] Inherited tests that go away have a [comparison of their strength](../../docs/pci/PCI-02/TEST-RETIREMENT.md). Tickets 106 and 31 delete no test file.
- [x] Every new file has a ledger entry. Notices and licence texts are unchanged.
- [x] Full CI on the published commit, and the owner has seen the results before PCI-06 uses them. The [CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52555562487) at `feb7b9a9d` passed on Linux and Windows, with 7,230 tests each. The owner accepted the results on 2026-12-29 (E-67). No real AWS account was scanned.
