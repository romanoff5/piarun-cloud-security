# 106 — AWS: findings, relations and the report say what is known

Status: claimed
Phase: PCI-05. Size: L. Blocked by: [30](30-aws-preprocessing.md).
Approval: owner, 2026-12-29 (E-64).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

The open [disagreements](../../../docs/pci/PCI-02/DISAGREEMENTS.md) about AWS are repaired: X-05, X-06, X-09, X-11, X-14 to X-16, X-18, X-59, X-65, X-68 to X-77, X-79 and X-80.
Missing data never looks like a passed check, and a harmless condition never makes the whole assessment incomplete.

## Rules

- One commit for each repair, with a test that fails before it. Changed findings are named in the commit and [below](#changed-findings).
- No new permission, no other request, the same option names, exit codes, rule IDs and report keys. Saved exceptions keep their meaning.

## Changed findings

| Fault | Rule | Change |
|---|---|---|
| X-68 | `ec2-unused-security-group` | Fewer: a group is unknown, and the finding incomplete, if EMR, CodeBuild or Lambda was not read completely in its Region |
| X-59 | – | No finding changes. A cluster whose VPC nothing tells is shown without one |
| X-79 | `vpc-custom-network-acls-allow-all-ingress`, `-egress`, `vpc-subnet-with-allow-all-ingress-acls`, `-egress-acls`; filter of instances with open network ACLs | More: an ACL that is open for `::/0` alone. The level "warning" stays |
| X-06 | `ec2-security-group-opens-icmp-to-all` | More: ICMPv6 from `::/0`, also in parts. The level "warning" stays |
| X-80 | – | Findings are not incomplete any more only because of an ended peering connection |
| X-65 | Rules about metric filters and alarms | A security event that only the hidden filter watched counts as watched |
| X-69 | `ses-identity-world-*-policy`, `sns-topic-world-*-policy` | An identity or a topic whose policies were not read counts as unknown and not as checked. No other finding changes |
| X-70 | Every rule | More, if AWS returns a resource that cannot be read: those after it in its list are judged now |
| X-76 | – | No finding changes. The number of functions of a role can be higher |
| X-71 | – | No finding changes. The attack surface shows open ports that were missing |
| X-72 | – | No finding changes |
| X-74 | – | No finding changes. The attack surface has other addresses. `DescribeCacheClusters` also asks for the nodes, with the same number of requests |
| X-73 | – | No finding changes. A bucket names more identities, and none of another partition |
| X-75 | `ec2-unused-security-group`, `ec2-default-security-group-in-use` | A group that only an idle Lambda function names is not unused any more. A default group that such a function uses is in use |
| X-77 | – | No finding changes |
