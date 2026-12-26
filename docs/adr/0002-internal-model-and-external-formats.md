# 2. The internal model is not the external format

2026-12-25. Accepted (decision E-07). [programme charter](../../.scratch/pci-programme/spec.md): "independently specified behavioural contracts", "compatibility".

`piarun.model` has typed, immutable objects and may change with every release. Users, scripts and old reports depend on results schema 1, on rule IDs and on exception files, described in
[EXTERNAL-CONTRACTS.md](../pci/EXTERNAL-CONTRACTS.md). `piarun.contracts` maps one to the other and is the only place that knows field names of schema 1.

Using schema 1 inside would be less work now. But it is a tree of dictionaries in which a missing field and a safe value look alike, which caused D-02, D-13 and a part of D-19.

**Added on 2026-12-26 (ticket 90).** What belongs to an account or Region and to no resource, such as a password policy, is a `Setting` with a place, a path and a value. Rules follow paths, so an
inventory can also be read as objects in objects (`Inventory.tree`), from the services down, with the same names as in the path of an item. This view points into the inventory and is computed from it; it is no second store of data. An absent value is
told apart from a refused request by the gaps that could hide it (`Inventory.look_up`).

**Consequences.** The mapping keeps fields that the model does not know, so nothing is lost on the way. The model uses the standard library only; a validation library would be a new
dependency without a need today. A new external schema needs its own record, converters in both directions and the owner's approval.
