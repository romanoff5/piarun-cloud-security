# 81 — Contracts between the parts

Status: done
Phase: PCI-03. Size: M. Blocked by: [80](80-typed-model.md).
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Provider, engine, rules and reports can be written and tested apart from each other.

## Scope

- Typed interfaces (`typing.Protocol`) and their written rules:
  - **Provider**: which services it knows, which permissions it needs, and an asynchronous stream of resources and gaps for a selection of services and Regions. Limits for parallel work,
    cancellation and cleanup are part of the contract. A failure is a gap and never an exception that ends other services.
  - **Rule**: ID, level, which resources it looks at, decision with an outcome and evidence, texts, references. A rule sees resources and gaps, and nothing else.
  - **Engine**: inventory and ruleset in, findings out; the same input gives the same output.
  - **Report**: finished results in, files out; no provider and no network.
- A small fake of each side for tests, in `tests/contract/`.
- Not in scope: a real provider, rule or engine; a plugin system.

## Tests

- One reusable test suite for each contract, which every later implementation has to pass. It is tried on the fakes.
- Fakes that break a rule are noticed: one that swallows a refused request, one that ignores cancellation, one with random order, one whose rule raises an error.

## Acceptance

- The path provider, engine, report runs with fakes, without inherited code and without a network.
- No interface has a part that no test uses.

## Rollback

Revert the commit; nothing else depends on it.

## Comments

2026-12-25: Implemented in commit `ddb44e4a4`. The full CI passed on `3bc13c1c3` (run 51838572759, Linux and Windows, 4,001 tests each).

- The contracts are in `piarun/providers`, `rules`, `engine` and `report`; the suites in `tests/contract/*_suite.py`. An implementation passes when its suite returns an empty list.
- 17 broken fakes are noticed. Every member of a contract is removed once, and its suite notices that.
- A rule decides about one resource at a time, or once about the service if it names no kind of resource. An error in a rule is an unknown item for this subject.
