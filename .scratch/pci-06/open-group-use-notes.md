# Notes on ticket 121 (X-122)

**Both files:** `evidence.fields` has a new entry, `open_group_use`, with the permitted values `known`, `none` and `not_applicable`. With `unknown`, or without the field, the proof is incomplete. The conditions are unchanged and do not ask the new field. The line endings are LF; the files in `given/121/` have CRLF.

**`...-in-use`:** only the proof changed.

**`...-not-used`:** new title, rationale and remediation, and four references. The texts say that the scan has seen no use, not that there is none. The remediation starts with the search for a resource that the scan missed. It says that a default group cannot be deleted, because this rule can flag one too.

| Reference | What it supports |
|---|---|
| Security group rules reference | A source of all IPv4 or all IPv6 addresses lets anybody in |
| Changing security groups | Groups belong to network interfaces; a changed rule applies to the associated resources |
| Deleting security groups | Not possible for a group that is used, that another group refers to, or that is a default group |
| Launch templates | A launch template can name a security group |

## Questions

1. **Networks that are everyone only together.** The rules also flag a network that covers all addresses together with others of the same permission, such as `0.0.0.0/1` and `128.0.0.0/1` (`cidr-is-all.json`). Does `open_group_use` count such a group as open to everyone? If it says `not_applicable`, the second rule flags the port with a complete proof although the use is not known.
2. **Another port is open.** The table does not have this case. If only SSH is open to everyone and the use is unknown, the rules for all other ports are not flagged but incomplete for this group too, although those ports are closed. This follows from one field for the whole group. Is it accepted?

## Found, not changed: rationale of `...-in-use`

It says that the port "can be reached from every address" because a resource uses the group. The conditions do not prove that: the resource may have no public address, or a network ACL may block the traffic. The file has no references either. A possible first sentence: "A resource uses this security group, and the group lets in _ARG_0_ traffic from all IPv4 or all IPv6 addresses." A last one could be: "Whether the resource has a public address, or a network ACL stops the traffic, is not checked."

## Checks

- All rows of the table, for both rules, with a small model written from the requirement. The conditions were modelled and not run, because they are unchanged. The engine of the product cannot be run in this folder.
- All four references open. No six words in a row match 13 AWS pages, the requirements or the guide. Some short phrases are shared with my own earlier rules.
