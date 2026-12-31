# Ticket 120: "nobody uses the default group" needs every possible user

Start from your own file, as it is now in the product: `given/120/ec2-default-security-group-in-use.json`. Write the result to `out/120/`, with a short `NOTES.md`. This answers the gap that you noted in ticket 119 (X-121).

A default group is called secure, with a complete proof, although something that can use it was not read. Your idea, `usage_inventory_status` in the proof, has the problem that you named: a group with a known user would be incomplete too, and so would groups that are not default groups. So the scan now gives each group a field for this question alone.

| `GROUP.default_group_use` | Meaning |
|---|---|
| `known` | A default group, and something that was read uses it |
| `none` | A default group that nothing uses, and everything that can use it was read |
| `unknown` | A default group without a known user, and something that can use it was not read or was not part of the scan |
| `not_applicable` | Another group, or a default group whose initial rules are gone |

The proof has to accept the three values that settle the question, and not `unknown`. A report without the field has no proof either.

| Group | Its rules | Something uses it | Everything was read | Answer |
|---|---|---|---|---|
| Default | Initial | Yes | Yes or no | Flagged, complete |
| Default | Initial | Not known | Yes | Not flagged, complete |
| Default | Initial | Not known | No | Not flagged, **incomplete** |
| Default | Changed | Any | Any | Not flagged, complete |
| Any other | Any | Any | Any | Not flagged, complete |

The conditions stay: they ask `used_by`, and that is right for a group that is flagged. Do not ask the new field in `conditions`. Title, references and all other fields stay. Check whether the last sentence of the rationale and the remediation still fit; if they do, change no text.
