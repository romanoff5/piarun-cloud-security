# 97 — Evidence: one module for each service

Status: needs-triage
Phase: PCI-04. Size: L, one commit for each service. Blocked by: [96](96-evidence-walk.md). Session: any; own code of category P4.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A change of one rule touches the module of its service only.

## Scope

- P6-G, second part: about 120 classifiers move to modules by service. Moved, not rewritten.
- `finding_confidence.py`: the lists of names become a property of each rule.

## Tests

- After each service: rule cases, evidence tests and reports of this service.
- A check that each evidence policy has exactly one owner.

## Acceptance

- `rule_evidence.py` is gone or a list of modules. No new file above 200 lines.

## Inherited lines

None: own code.

## Rollback

Revert the commit of one service.
