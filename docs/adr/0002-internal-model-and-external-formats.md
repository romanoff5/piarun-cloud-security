# 2. The internal model is not the external format

2026-12-25. Accepted (decision E-07). [programme charter](../../.scratch/pci-programme/spec.md): "independently specified behavioural contracts", "compatibility".

`piarun.model` has typed, immutable objects and may change with every release. Users, scripts and old reports depend on results schema 1, on rule IDs and on exception files, described in
[EXTERNAL-CONTRACTS.md](../pci/EXTERNAL-CONTRACTS.md). `piarun.contracts` maps one to the other and is the only place that knows field names of schema 1.

Using schema 1 inside would be less work now. But it is a tree of dictionaries in which a missing field and a safe value look alike, which caused D-02, D-13 and a part of D-19.

**Consequences.** The mapping keeps fields that the model does not know, so nothing is lost on the way. The model uses the standard library only; a validation library would be a new
dependency without a need today. A new external schema needs its own record, converters in both directions and the owner's approval.
