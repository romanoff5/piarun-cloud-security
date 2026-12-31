# 73 — Architecture ratchet: JavaScript functions and dependency direction

Status: needs-info
Phase: PCI-07, before the new viewer. Size: M. Blocked by: [72](72-ratchet-ci.md).
Approval: open. See the [proposal](../../../docs/pci/PCI-02/ARCHITECTURE-RATCHET.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The limits also hold for functions of the new viewer, and `piarun` does not import inherited code.

## Scope

- Function length, complexity and parameters for JavaScript, with a maintained parser that passes the review of license and advisories. Without such a parser the ticket ends with
  "not measured", and nothing is claimed.
- Import rules: `piarun` never imports `ScoutSuite`; SDKs only in adapters; no cycles. Together with the import checks of PCI-03.
- Not in scope: inherited scripts beyond their baseline, bundled libraries.

## State (2026-12-31)

**Import rules: done.** Most of them came with PCI-03. New in `tools/pci_boundaries.py`: modules that import each other, also inside functions; and `importlib.import_module` under another name, `importlib.util`, `importlib.machinery` and `runpy`. One circle was found, between the two modules `coverage_reconciliation*`; their shared functions are in `coverage_sources.py` now.

**JavaScript: waits for the owner**, because a parser is a new dependency and a download. Compared on PyPI on that day:

| Parser | Licence | Newest version | Fits |
|---|---|---|---|
| `tree-sitter` 0.27.0 with `tree-sitter-javascript` 0.25.0 | MIT | 2026-11-23 and 2025-09-01 | Yes: wheels for Python 3.14 on Windows and Linux, less than 1 MB, no further packages, no known advisory on PyPI. A test tool only, never part of the product |
| `esprima` 4.0.1 | BSD | 2018-08-24 | No: not maintained |

## Tests

- The pairs of ticket 71 for JavaScript.
- A forbidden import, also inside a function and through `importlib`, fails.

## Acceptance

- Definitions for JavaScript are documented next to those for Python.

## Rollback

Revert the commit; nothing else depends on it.
