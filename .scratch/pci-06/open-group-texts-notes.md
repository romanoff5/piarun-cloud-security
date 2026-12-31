# Notes on ticket 124 (X-125)

Seven files changed. Titles, identifiers, arguments, paths, conditions and proofs are the same as in `given/124/`, and no reference was removed. The line endings are LF; the files in `given/124/` have CRLF.

## Five rationales

| File | What the text now says about its limit | New references |
|---|---|---|
| `rds-security-group-allows-all` | Neither the use of the group nor whether an instance can be reached is checked. The login is the only protection only if nothing else is in the way | None |
| `redshift-security-group-whitelists-all` | The rule looks for no cluster with the group and tests no connection | None |
| `ec2-security-group-opens-port-to-all` | Not known: what listens, use of the group, public address, route, network ACL | Internet gateways, network ACLs |
| `ec2-security-group-opens-port-range` | The same. The public address is named only for a source on the internet, because the source can also be a private network | The same two |
| `ec2-security-group-opens-icmp-to-all` | Answers come only from resources that use the group and that the other settings let through; none of this is checked | The same two |

The remediations of these five files are unchanged.

## Two additions to remediations

- `ec2-unused-security-group`: names AWS Batch, AWS Glue and Amazon ECS, each with its API page. The pages show that a compute environment, a connection and a service keep IDs of security groups. That they can do so while nothing runs follows from this, but no page says it in these words.
- `ec2-security-group-opens-known-port-to-all-in-use`: an open connection can outlast the change. The text also names the way of AWS to end it, a network ACL, and that this acts on the whole subnet. Both facts are on pages that the file already had. To stay at four sentences, the part about a range of ports moved into the second one.

## Checks

- All 18 AWS pages that I compared open, among them every reference of the seven files. No six words in a row of the new texts match them or a requirement.
- The five rationales share only the phrase "from all IPv4 or all IPv6 addresses" (two files).
- Nothing was run in the engine of the product, which is not in this folder.
