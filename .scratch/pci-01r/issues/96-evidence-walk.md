# 96 — Evidence: walk and counts on the model

Status: needs-triage
Phase: PCI-04. Size: M. Blocked by: [94](94-bridge-and-package.md). Session: any; own code of category P4.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The evidence of a finding is gathered by one part that walks through the model, and no longer by one function of 1,800 lines of module.

## Scope

- P6-G, first part: the function that walks through resources and counts is written with the engine, on the typed model ([review](../../../docs/pci/PCI-03/LOCAL-MODULES.md)).
- The classifiers stay where they are and are called over the bridge.

## Tests

- Evidence of all rule cases is equal before and after.
- No evidence calls insecure what no rule flags (existing test).

## Acceptance

- Reports are equal. Large functions of this file leave the baseline of the ratchet.

## Inherited lines

None: `rule_evidence.py` is own code.

## Rollback

Revert the commit; the old walk is still there until ticket 100.
