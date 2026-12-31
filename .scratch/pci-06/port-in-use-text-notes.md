# Notes on REQUIREMENTS-122 (X-124, X-123)

The heading of the requirement says ticket 123; the file and the folders say 122. The results are in `out/122/`.

## Changed: `ec2-security-group-opens-known-port-to-all-in-use.json`

- **Rationale, remediation:** new. The rationale claims only the open rule and the use of the group, and names the four things that the rule does not look at. **References:** five, new.
- **Title:** checked and kept. It says what the group allows, not that the port can be reached, and it matches the title of `...-not-used`.
- All other fields are the same as in `given/122/`. The line endings are LF; the files in `given/122/` have CRLF.

| Reference | What it supports |
|---|---|
| Security group rules reference | A source of all IPv4 or all IPv6 addresses lets anybody in; a security group can be the source |
| Changing security groups | A changed rule applies to all resources of the group |
| Connection tracking | Removing such a rule can interrupt open connections at once |
| Internet gateways | A resource needs a public address and a route to be reached from the internet |
| Network ACLs | They allow or deny traffic for a subnet |

"Can" break at once is on purpose: tracked connections go on until they time out. So a connection of an intruder can also outlive the change. The remediation does not say this.

## Checked, not written anew: `ec2-unused-security-group.json`

The texts still fit.

- **"a service outside of the scan"** stays right. The scan now has to cover network interfaces, EMR, CodeBuild and Lambda, but other services keep the ID of a group in their settings too, also while nothing runs. Examples from the AWS API pages: compute environments of AWS Batch (`securityGroupIds`), connections of AWS Glue (`SecurityGroupIdList`), and services of Amazon ECS (`securityGroups`).
- **"so its rules protect or open nothing at the moment"** has a better basis than before, because the network interfaces were read.
- **Remediation:** it names launch templates, Auto Scaling groups, other security groups and infrastructure code, but not these other services. It does not become wrong through X-123, so I left it. "or another service" could be added with the next change of this file.

## Checks

- All five references open. No six words in a row match 10 AWS pages or this requirement. Some phrases are shared with my own earlier rules for open ports.
- Conditions and proof are unchanged. Nothing was run in the engine of the product, which is not in this folder.
