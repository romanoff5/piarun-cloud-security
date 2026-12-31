# Ticket 123: an open group in use is not proof that the port can be reached

Start from your own files, as they are now in the product: `given/122/`. Write the results to `out/122/`, with a short `NOTES.md`. The [guide](WRITING-GUIDE.md) applies. This is X-124, which you found with ticket 121.

## Change: `ec2-security-group-opens-known-port-to-all-in-use.json`

The rationale says that the port can be reached from every address. The rule proves only two things: the security group lets in every IPv4 or every IPv6 address on this port, and something that was read uses the group.

The texts have to claim only that. They have to say that the rule does not check whether

- the resource has a public address,
- a route leads to it,
- a network ACL stops the traffic,
- a service listens on the port.

So an open group is no confirmed exposure. It is still worth the level it has: only these other settings, if any, are in the way. Check the title and the remediation too. The remediation should help somebody who has a resource in use behind the group. Give a page of AWS for every statement that needs one; the file has no references now.

Identifier, arguments, path, conditions and proof stay as they are.

## Check only: `ec2-unused-security-group.json`

A group without a known user is now a finding of this rule only if every service that can use a group was part of the scan and was read: network interfaces, EMR, CodeBuild and Lambda. Before, a scan of EC2 alone was enough (X-123). Say in `NOTES.md` whether the texts still fit, above all "a service outside of the scan". Write a new file only if they do not.
