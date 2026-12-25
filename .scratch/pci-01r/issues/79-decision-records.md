# 79 — First architecture decision records

Status: done
Phase: PCI-03. Size: S. Blocked by: nothing.
Approval: the owner started PCI-03 on 2026-12-25 (E-28). Specification: [PCI-03](../../pci-03/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The decisions that every later phase depends on stand in `docs/adr/`, short and with their reasons.

## Scope

- [1: separate package with a bridge](../../../docs/adr/0001-separate-package-with-a-bridge.md), [2: internal model and external formats](../../../docs/adr/0002-internal-model-and-external-formats.md), [3: outcomes](../../../docs/adr/0003-outcomes-are-derived-and-unknown-is-one.md).

## Tests

- Links are checked. The directions of record 1 are checked by ticket [77](77-import-boundaries.md).

## Acceptance

- Each record names the charter requirement, the decision, the rejected way and the consequences.

## Rollback

Revert the commit; nothing else depends on it.
