# 80 — Typed internal model

Status: done
Phase: PCI-03. Size: M. Blocked by: nothing; [77](77-import-boundaries.md) and [79](79-decision-records.md) are done.
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Collectors, engine and reports of `piarun` exchange typed objects that cannot express "secure" without evidence.

## Scope

- `piarun.model`, standard library only, immutable, with full type annotations:
  - **Place**: provider, partition, account, service, Region or global.
  - **Resource**: kind, ID, name, ARN if there is one, place, tags, observed properties with their original values and time stamps.
  - **Gap**: place, status, reason code, operation if known. An empty inventory and an incomplete one are different.
  - **Checked item**: resource, the setting inside of it, stable key, outcome, evidence.
  - **Evidence**: observed values and where they came from; a value that is absent is marked as absent.
  - **Finding**: rule ID, level, items, excepted items. State and numbers are computed ([ADR 3](../../../docs/adr/0003-outcomes-are-derived-and-unknown-is-one.md)).
- Names from [GLOSSARY.md](../../../GLOSSARY.md). A missing term is added there first.
- `piarun` gets a ledger entry with the exposure of the session.
- Not in scope: reading or writing files, evaluation of rules, any field name of schema 1.

## Tests

- Every combination of outcomes gives the state that ADR 3 describes; one unknown item prevents "secure"; an insecure one stays visible beside unknown ones.
- A gap in one Region makes the claims of its service incomplete, and of no other service.
- Objects cannot be changed; equal content is equal; order of input does not matter where the meaning has no order.
- Secret values: a resource cannot be created with a property that a collector marked as secret, except as "present".
- 100,000 resources and items: time and memory are measured and recorded, without a gate.

## Acceptance

- No import outside of the standard library. Ratchet, boundaries and ledger pass without an exception.
- The product is unchanged: nothing imports the package yet.

## Rollback

Revert the commit; nothing else depends on it.

## Comments

2026-12-25: Implemented in commit `9bc0384f1`. The full CI passed on `3bc13c1c3` (run 51838572759, Linux and Windows, 4,001 tests each).

- Measured with `python -B -m tests.contract.measure_model`, Python 3.14 on Windows: 100,000 resources and items are built in 2.0 s and keep 115 MiB, with 142 MiB at most. Status and numbers of
  the finding take 0.04 s.
- Decisions that the records do not contain: a finding whose insecure items are all accepted has the status "excepted" and not "secure". A finding of level review never says "secure". `Results` has
  the field `limited`, because a scan of selected services has not read the whole account (added with ticket 82).
- The ledger got the kind `component` for product code. It allows no inherited source.
