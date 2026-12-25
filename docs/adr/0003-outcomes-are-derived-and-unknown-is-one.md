# 3. Unknown is an outcome, and a finding derives its state

2026-12-25. Accepted. [programme charter](../../.scratch/pci-programme/spec.md): "preserve or improve assessment correctness". `AGENTS.md`: a failed collection never becomes a passing result.

Every checked item has one outcome: secure, insecure, unknown or not applicable ([GLOSSARY.md](../../GLOSSARY.md)). A missing value, a refused request, an error in a rule and a value of the
wrong type are unknown. The state of a finding is computed from its items and the gaps of its data, and cannot be set. A finding with nothing insecure and something unknown is incomplete.

In the inherited engine the state is a field that several places write, and "not flagged" means both "secure" and "nobody could tell". Most defects that PCI-02 found come from there.

**Consequences.** The model has no way to say "passed" without evidence. Reports show more incomplete findings than tools that hide the difference. An insecure item stays visible when other
items are unknown.
