# Ticket 124: five texts about open groups claim only what the rule sees

Start from your own files, as they are now in the product: `given/124/`. Write the results to `out/124/`, with a short `NOTES.md`. The [guide](WRITING-GUIDE.md) applies. It is the same fault as X-124, in five more rules (X-125).

Identifiers, arguments, paths, conditions, proofs and references that still fit stay as they are. Change only texts, and only where it is needed: these are good texts with a sentence or two that go too far. Give a page of AWS for every new statement that needs one.

## What each rule proves, and what it does not

| Rule | It proves | It does not check, and the text has to say so |
|---|---|---|
| `rds-security-group-allows-all` | The IP ranges of a DB security group cover every IPv4 or every IPv6 address | Whether a DB instance uses the group (the text says this already), and whether one that does can be reached |
| `redshift-security-group-whitelists-all` | The IP ranges of a cluster security group cover every IPv4 or every IPv6 address | Whether a cluster uses the group, and whether one that does can be reached |
| `ec2-security-group-opens-port-to-all` | An inbound permission of the group lets every IPv4 or every IPv6 address in, on a TCP or UDP port or a range of ports | Whether anything uses the group, a public address, a route, a network ACL |
| `ec2-security-group-opens-port-range` | An inbound permission of the group covers a range of ports, for any source | The same, and what listens there |
| `ec2-security-group-opens-icmp-to-all` | An inbound permission of the group lets every address in with ICMP or ICMPv6 | The same as for `...-port-to-all` |

The sentences to look at first: "accepts connections from the whole internet, so only the database login protects its data"; "From any address, a client can reach the database port"; "Strangers can send traffic to the resources of this group"; "is reachable at once"; "Strangers can find out which addresses of this group answer". An open group is one open layer and no confirmed exposure. The consequence may stay in the text if it is clear that it needs the other settings, too.

`ec2-security-group-opens-all-ports-to-all` and `ec2-security-group-opens-known-port-to-all`, which are yours, already do this well. The new sentences may be as short as theirs. Do not repeat the same sentence word for word in all five.

## Two small additions from your notes on ticket 123

- `ec2-unused-security-group`: the remediation also asks to look at services that keep the ID of a group in their settings while nothing of them runs. Name only services for which you give a page.
- `ec2-security-group-opens-known-port-to-all-in-use`: the remediation also says that a connection which already exists can go on after the change, so that somebody who suspects an intruder does not rely on it alone.
