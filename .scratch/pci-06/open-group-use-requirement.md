# Ticket 121: an open port, and nobody knows whether the group is used

Start from your own files, as they are now in the product: `given/121/`. Write the results to `out/121/`, with a short `NOTES.md`. It is the same fault as in ticket 120, in the two rules `ec2-security-group-opens-known-port-to-all-in-use.json` and `...-not-used.json` (X-122). The [guide](WRITING-GUIDE.md) applies.

Both rules decide with `used_by`, which is only there if something that was read uses the group. If something that can use the group was not read, the first rule calls the group secure and the second one says "nothing uses this security group now", both with a complete proof.

The scan now gives each group a field. `GROUP` is `ec2.regions.id.vpcs.id.security_groups.id`.

| `GROUP.open_group_use` | Meaning |
|---|---|
| `known` | The group lets everyone in, on any port, and something that was read uses it |
| `none` | It lets everyone in, nothing uses it, and everything that can use it was read |
| `unknown` | It lets everyone in and has no known user, and something that can use it was not read or was not part of the scan |
| `not_applicable` | No port of the group is open to everyone |

## Proof

The proof of both rules accepts the three values that settle the question, and not `unknown`. A report without the field has no proof either.

| Port open to everyone | Something uses the group | Everything was read | `...-in-use` | `...-not-used` |
|---|---|---|---|---|
| Yes | Yes | Yes or no | Flagged, complete | Not flagged, complete |
| Yes | Not known | Yes | Not flagged, complete | Flagged, complete |
| Yes | Not known | No | Not flagged, **incomplete** | **Flagged, incomplete** |
| No port at all | Any | Any | Not flagged, complete | Not flagged, complete |

The conditions of both files stay. **An open port with an unknown use must stay a finding of the second rule**, because no other rule of this ruleset reports these ports.

## Texts of `...-not-used`

The second rule can now flag a group that may be in use after all. Title, rationale and remediation have to be right for that case too: they may say what the scan knows, and not that nothing uses the group or that the port is not exposed. The remediation must not lead somebody to delete a group that is needed without checking its use first. Your texts of `ec2-unused-security-group` solved the same problem. Keep the title close to the present one. Give a page of AWS for every statement that needs one; the file has no references now.

`...-in-use`: check the texts. They are about groups with a known user, so they should not need a change.
