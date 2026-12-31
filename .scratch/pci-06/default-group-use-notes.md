# Notes on ticket 120 (X-121)

**Changed:** `evidence.fields` of `ec2-default-security-group-in-use.json` has a third entry, `default_group_use`, with the permitted values `known`, `none` and `not_applicable`. With `unknown`, or without the field, the proof is incomplete. Compared with `given/120/`, all other fields are the same. The line endings are LF; the file in `given/120/` has CRLF.

**Conditions:** unchanged. They do not ask the new field.

**Texts:** checked, no change needed. The last sentence of the rationale says that the finding does not name the resources. The remediation speaks of all resources that use the group and does not say that the scan knows them all, so both also fit a group with a known user if something else was not read.

**`name` and `is_default_configuration` stay in the proof.** The table of the new field does not say which value it has if one of these two was not read. With them in the proof, such a group is incomplete whatever the new field says.

**Tested:** all lines of the table in the requirement, with a small model of the proof written from the descriptions in tickets 118 to 120. Not tested with the engine of the product, which cannot be run in this folder.
