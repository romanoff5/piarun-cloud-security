# 20 — Notices for the repository and source distributions

Status: ready-for-agent
Phase: Distribution, Part A. Size: S. Blocked by: nothing.
Approval: A-07. See the [decision log](../../../docs/pci/PCI-01/PCI-01R-DECISION-LOG.md#approvals-needed).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The notices for material that is distributed today are complete (L-02, L-10).

## Scope

- Restore the BSD-3-Clause notice for the container files, with its origin.
- Name the sources of the copied parts from botocore and Opinel, after a check of the license of Opinel.
- Name the template of the code of conduct, if it can be found.

## Tests

- The wheel and the source distribution contain the notices.

## Acceptance

- No present notice is removed or changed in meaning.
- The license of the project stays `GPL-2.0-only`.

## Rollback

Revert the commit; nothing else depends on it.
