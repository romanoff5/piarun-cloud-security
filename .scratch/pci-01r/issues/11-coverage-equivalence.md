# 11 — Proof of equal coverage before a test is deleted

Status: ready-for-agent
Phase: PCI-02. Size: S. Blocked by: [02](02-contract-test-harness.md).
Approval: with the phase.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Old tests can be retired later without losing protection.

## Scope

- A method that injects faults into the tested behaviour and lists which test finds which fault.
- A list of the 83 test, fixture, tool and CI files with inherited content, with the component they belong to and the phase in which each can go.
- A trial with one inherited test module.

## Tests

- The trial shows at least one fault that a weaker replacement would miss.

## Acceptance

- **Nothing is deleted in this ticket.** Deletion happens with the replacement of the component, with the list of faults attached.

## Rollback

Revert the commit; nothing else depends on it.
