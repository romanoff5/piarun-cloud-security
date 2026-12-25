# PCI-03 — Contracts and full governance

Date: 2026-12-25. Status: started by the owner on 2026-12-25 (E-28). Tickets 71, 72 and 77 to 83 are done. [Acceptance](../../docs/pci/PCI-03/ACCEPTANCE.md); accepted by the owner on 2026-12-26 (E-38).
Charter: [PCI programme charter](../pci-programme/spec.md). Roadmap: [PCI-03](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#pci-03-contracts-and-full-governance---effort-m).

## Problem

The next phases replace the engine, the AWS runtime and the reports side by side. They would have to exchange today's untyped dictionaries, in which missing data and safe data look alike, and
nothing would stop new code from using inherited code.

## Goal

Before the first replacement starts, it is written and tested what the parts of `piarun` exchange, how that becomes results schema 1, and which boundaries CI enforces. Scan results do not
change in this phase.

## Charter requirements and how this phase meets them

| Charter | Here |
|---|---|
| Specified from requirements, public documentation and contracts | Tickets name their sources; code of the data formats is written by a session that has not read inherited code |
| Independent architecture | Separate package, checked directions ([ADR 1](../../docs/adr/0001-separate-package-with-a-bridge.md)) |
| Preserve correctness and compatibility | Schema 1 stays ([ADR 2](../../docs/adr/0002-internal-model-and-external-formats.md)); unknown is an outcome ([ADR 3](../../docs/adr/0003-outcomes-are-derived-and-unknown-is-one.md)) |
| Evidence of decisions and provenance | Decision records and ledger entries |
| Retain independent components, no unnecessary rewrite | Review of the 50 local modules without inherited imports |

## Tickets

| Ticket | Size | Session | Blocked by |
|---|---|---|---|
| [71](../pci-01r/issues/71-ratchet-checker.md), [72](../pci-01r/issues/72-ratchet-ci.md) Architecture ratchet | M, S | Any | - |
| [77 Import boundaries](../pci-01r/issues/77-import-boundaries.md) | S | Any | - |
| [78 Inherited lines only go down](../pci-01r/issues/78-inherited-lines-go-down.md) | S | Any | 71 |
| [79 First decision records](../pci-01r/issues/79-decision-records.md) | S | Any | - |
| [80 Typed internal model](../pci-01r/issues/80-typed-model.md) | M | New | 77, 79 |
| [81 Contracts between the parts](../pci-01r/issues/81-part-contracts.md) | M | New | 80 |
| [82 Mapping to results schema 1](../pci-01r/issues/82-mapping-to-schema-1.md) | M | New, required | 80 |
| [83 Review of independent local modules](../pci-01r/issues/83-review-local-modules.md) | M | Any | - |

"New" is a session that has not read inherited code. The [independence standard](../../docs/pci/PCI-01/PCI-01-ROADMAP.md#independence-standard) asks for it for data formats (82) and allows
ordinary development for the rest; one session for 80 to 82 gives the better evidence without more work. It reads this specification, the decision records,
[EXTERNAL-CONTRACTS.md](../../docs/pci/EXTERNAL-CONTRACTS.md), [GLOSSARY.md](../../GLOSSARY.md), the ledger rules and `tests/contract/`, and nothing in `ScoutSuite/`.

## Not in scope

- The engine (PCI-04), collectors (PCI-05), rules (PCI-06), a new external schema, changes of scan results.
- Shipping `piarun` in the wheel. That comes with its first use in PCI-04.

## Acceptance of the phase

- [x] A result of a synthetic scan goes through the model and back to schema 1 without a difference, in both formats, for complete and incomplete scans.
- [x] A deliberate violation of each boundary, limit and ledger rule fails CI checks.
- [x] A reviewer traces one component from its sources over the ledger to the commit.
- [x] Contract tests, golden files and scan results of today's product are unchanged.
- [x] The owner has seen the results before PCI-04 starts.
