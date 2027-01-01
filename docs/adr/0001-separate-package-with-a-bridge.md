# 1. The new implementation is a separate package with a bridge

2026-12-25. Accepted (approvals A-01, E-28). [programme charter](../../.scratch/pci-programme/spec.md): "progressively replace remaining upstream-derived implementation", "incremental, reversible changes".

New code goes to the package `piarun` in this repository. It never imports `ScoutSuite`. The inherited program may use it only from `ScoutSuite/bridge/`, which belongs to the old side and
is deleted with it. Editing inherited files step by step would leave a derived work, and a new repository would mean two products for one maintainer.

`piarun` has the parts `model`, `contracts`, `legacy`, `rules`, `engine`, `providers`, `report` and `scan`. `model` depends on nothing. Cloud SDKs are used in `providers` only. Dependencies
run in one direction; `tools/pci_boundaries.py` holds the exact list and fails in CI for every other import. It also fails if modules of `piarun` import each other in a circle, even inside a function (ticket 73). A new part, or a new direction, changes this record first.

**Consequences.** Every replacement can be switched back while the old part exists. Code that both sides need is written twice for a time. The package came into the wheel and the
source distribution with PCI-04 ([ticket 94](../../.scratch/pci-01r/issues/94-bridge-and-package.md)), a few commits before the bridge that uses it. Since ticket 100 the bridge is the only way to evaluate rules.
