# Notes on ticket 119 (X-119)

**Changed:** in both files the type of `name` in `evidence.fields` is `text` instead of `string`. Compared with `given/119/`, all other fields and their order are the same. The line endings are LF; the files in `given/119/` have CRLF.

**Not tested:** the type `text` is not described in RULE-FORMAT.md, and the engine cannot be run in this folder. The table of the requirement still has to be tested with the engine.

**Looked at and left alone:** `usage_inventory_status` keeps its list `["complete"]`, because the collector sets it.

## Found, not changed

`ec2-default-security-group-in-use` does not ask whether every use of the group was read. `used_by` is only there if something that was read uses the group. If a service could not be read (`usage_inventory_status` is `failed`) and `used_by` is absent, the rule does not flag a default group with its initial rules, and the proof is complete although a use may have been missed.

`"usage_inventory_status": ["complete"]` in the proof, as in `ec2-unused-security-group`, would show this. But then a group with a known use would be incomplete too as soon as one service was not read, although its finding is certain. So this is a decision for the owner.
